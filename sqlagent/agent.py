"""
ReAct-based SQL Database Agent
"""

import json
import re
from typing import Dict, List, Optional, Any
from .model import GeminiModel
from .tools import SQLTools, Tool


class SQLAgent:
    """ReAct-based SQL Database Agent"""
    
    def __init__(self, model: GeminiModel, db_path: str, tools: List[Tool] = None, max_steps: int = 10):
        """
        Initialize SQL Agent
        
        Args:
            model: Language model (GeminiModel instance)
            db_path: Path to SQLite database
            tools: Custom tools (if None, uses default SQL tools)
            max_steps: Maximum reasoning steps
        """
        self.model = model
        self.db_path = db_path
        self.max_steps = max_steps
        self.trace = []
        
        # Initialize SQL tools
        self.sql_tools = SQLTools(db_path)
        
        # Setup tools
        if tools is None:
            self.tools = self.sql_tools.get_tools()
        else:
            # Merge custom tools with SQL tools
            self.tools = self.sql_tools.get_tools()
            for tool in tools:
                self.tools[tool.name] = tool
        
        # Build system prompt
        self.system_prompt = self._build_system_prompt()
    
    def _build_system_prompt(self) -> str:
        """Build the ReAct system prompt"""
        tools_desc = "\n".join([
            f"- {tool.name}({', '.join(f'{k}: {v}' for k, v in tool.parameters.items()) if tool.parameters else 'no parameters'}): {tool.description}"
            for tool in self.tools.values()
        ])
        
        prompt = f"""You are a SQL database assistant. You MUST follow the ReAct format STRICTLY.

AVAILABLE TOOLS:
{tools_desc}

CRITICAL: Provide ONLY ONE step at a time. Format each response as:
THOUGHT: <your brief reasoning>
ACTION: <tool_name>{{"param": "value"}}

Then STOP and WAIT for the OBSERVATION.

When ready to answer: FINAL ANSWER: <your answer>

RULES:
- ONE action per response
- Use valid JSON for parameters
- Only SELECT queries (no INSERT/UPDATE/DELETE/DROP)
- Wait for tool results before next step

Example step:
THOUGHT: I need to see available tables
ACTION: list_tables{{}}

Now respond with ONE step."""
        return prompt
    
    def _parse_action(self, text: str) -> tuple[Optional[str], Optional[Dict]]:
        """Parse ACTION from LLM response"""
        action_pattern = r'ACTION:\s*(\w+)\s*(\{[^}]*\})?'
        match = re.search(action_pattern, text, re.IGNORECASE)
        
        if not match:
            return None, None
        
        tool_name = match.group(1)
        params_str = match.group(2) or '{}'
        
        try:
            params = json.loads(params_str)
            return tool_name, params
        except json.JSONDecodeError:
            return tool_name, {}
    
    def _extract_thought(self, text: str) -> Optional[str]:
        """Extract THOUGHT from LLM response"""
        thought_pattern = r'THOUGHT:\s*(.+?)(?=\n(?:ACTION|FINAL ANSWER)|$)'
        match = re.search(thought_pattern, text, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else None
    
    def _extract_final_answer(self, text: str) -> Optional[str]:
        """Extract FINAL ANSWER from LLM response"""
        answer_pattern = r'FINAL ANSWER:\s*(.+)'
        match = re.search(answer_pattern, text, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else None
    
    def _execute_tool(self, tool_name: str, params: Dict) -> str:
        """Execute a tool and return result"""
        if tool_name not in self.tools:
            return f"Error: Tool '{tool_name}' not found. Available: {list(self.tools.keys())}"
        
        tool = self.tools[tool_name]
        try:
            result = tool.function(**params)
            return str(result)
        except TypeError as e:
            return f"Error: Invalid parameters for {tool_name}. Expected: {tool.parameters}. Error: {e}"
        except Exception as e:
            return f"Error executing {tool_name}: {str(e)}"
    
    def run(self, query: str, verbose: bool = True) -> str:
        """
        Run the agent on a user query
        
        Args:
            query: Natural language query
            verbose: Print step-by-step execution
            
        Returns:
            Final answer string
        """
        if verbose:
            print(f"\n{'='*60}")
            print(f"USER QUERY: {query}")
            print(f"{'='*60}\n")
        
        # Initialize conversation
        conversation = f"{self.system_prompt}\n\nUser Query: {query}\n\n"
        self.trace = [f"USER QUERY: {query}\n"]
        
        # ReAct loop
        for step in range(self.max_steps):
            if verbose:
                print(f"--- Step {step + 1}/{self.max_steps} ---")
            
            try:
                # Get LLM response
                llm_output = self.model.generate(conversation)
                
                if verbose:
                    print(f"\n{llm_output}\n")
                
                # Check for final answer
                final_answer = self._extract_final_answer(llm_output)
                if final_answer:
                    # Collect final step info
                    thought = self._extract_thought(llm_output)
                    if thought:
                        self.trace.append(f"THOUGHT: {thought}")
                    
                    tool_name, params = self._parse_action(llm_output)
                    if tool_name:
                        self.trace.append(f"ACTION: {tool_name}{json.dumps(params)}")
                        observation = self._execute_tool(tool_name, params)
                        self.trace.append(f"OBSERVATION: {observation}")
                    
                    self.trace.append(f"\nFINAL ANSWER: {final_answer}")
                    
                    if verbose:
                        print(f"{'='*60}")
                        print(f"FINAL ANSWER: {final_answer}")
                        print(f"{'='*60}\n")
                    
                    return final_answer
                
                # Extract thought
                thought = self._extract_thought(llm_output)
                if thought:
                    self.trace.append(f"THOUGHT: {thought}")
                
                # Parse and execute action
                tool_name, params = self._parse_action(llm_output)
                if tool_name:
                    self.trace.append(f"ACTION: {tool_name}{json.dumps(params)}")
                    
                    if verbose:
                        print(f"Executing: {tool_name}{json.dumps(params)}")
                    
                    # Execute tool
                    observation = self._execute_tool(tool_name, params)
                    self.trace.append(f"OBSERVATION: {observation}")
                    
                    if verbose:
                        print(f"OBSERVATION: {observation}\n")
                    
                    # Add to conversation
                    conversation += f"{llm_output}\nOBSERVATION: {observation}\n\n"
                else:
                    # No action found
                    conversation += f"{llm_output}\n\nPlease provide an ACTION or FINAL ANSWER.\n\n"
                    
            except Exception as e:
                error_msg = f"Error in step {step + 1}: {str(e)}"
                if verbose:
                    print(f"❌ {error_msg}\n")
                self.trace.append(f"ERROR: {error_msg}")
                conversation += f"\nError occurred: {error_msg}. Please try again.\n\n"
        
        # Max steps reached
        partial_answer = "Maximum steps reached. Could not complete the query."
        self.trace.append(f"MAX STEPS REACHED: {partial_answer}")
        
        if verbose:
            print(f"\n⚠️  {partial_answer}")
        
        return partial_answer
    
    def get_trace(self) -> str:
        """Get full execution trace"""
        return "\n".join(self.trace)
    
    def close(self):
        """Close database connection"""
        self.sql_tools.close()
