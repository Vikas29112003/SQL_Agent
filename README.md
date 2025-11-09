# SQL Database Agent (From Scratch)

A production-ready SQL Database Agent built from scratch using the ReAct (Reasoning + Acting) pattern. This agent can understand natural language queries, interact with SQL databases, and provide accurate results.

## Overview

This project implements an autonomous agent that:
- **Understands** natural language questions about databases
- **Explores** database schemas dynamically
- **Executes** SQL queries safely (SELECT-only)
- **Recovers** from errors with retry logic
- **Explains** its reasoning step-by-step

**Key Features:**
- ✅ ReAct pattern (THOUGHT → ACTION → OBSERVATION → FINAL ANSWER)
- ✅ 3 SQL tools: list_tables, describe_table, query_database
- ✅ Safety: SELECT-only validation, LIMIT 100 enforcement
- ✅ Retry logic: Exponential backoff for API failures
- ✅ Clean API: Interface (`agent.run(query)`)

## Installation

1. **Clone the repository:**
```bash
git clone https://github.com/Vikas29112003/SQL_Agent.git
cd SQL_Agent
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure API key:**
```bash
# Copy the example file
cp .env.example .env

# Edit .env and add your Google Gemini API key

nano .env  # or use any text editor
```

Your `.env` file should contain:
```
GEMINI_API_KEY=your_actual_api_key_here
```

## Usage

### Quick Start (One-Line Command)

Run a query directly from the command line:

```bash
python -c "from sqlagent import SQLAgent, GeminiModel; from dotenv import load_dotenv; import os; load_dotenv(); agent = SQLAgent(model=GeminiModel(api_key=os.getenv('GEMINI_API_KEY'), model_name='gemini-2.5-flash'), db_path='sample.db'); print(agent.run('How many employees are in the database?')); agent.close()"
```

### Programmatic Usage

Create a Python script to use the agent:

```python
from sqlagent import SQLAgent, GeminiModel
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Initialize model with API key
model = GeminiModel(
    api_key=os.getenv("GEMINI_API_KEY"),
    model_name="gemini-2.5-flash"
)

# Create agent
agent = SQLAgent(model=model, db_path="sample.db")

# Run queries
queries = [
    "How many employees are in the database?",
    "What is the average salary in the Engineering department?",
    "Who are the top 3 highest paid employees?"
]

for query in queries:
    print(f"\nQuery: {query}")
    result = agent.run(query, verbose=True)
    print(f"Result: {result}\n")

# Close connection
agent.close()
```

Save this as `run_agent.py` and execute:
```bash
python run_agent.py
```

### Example Queries

Try these natural language questions:
- "How many employees are in the database?"
- "What is the average salary in the Engineering department?"
- "List all departments and their employee counts"
- "Show me the top 5 highest paid employees"
- "Which department has the most employees?"

## Tools Documentation

| Tool | Parameters | Returns | Description |
|------|-----------|---------|-------------|
| `list_tables` | None | `List[str]` | Returns list of all table names in the database |
| `describe_table` | `table_name: str` | `str` | Returns schema (columns, types) and row count for a table |
| `query_database` | `query: str` | `str` | Executes SELECT query with safety checks and LIMIT enforcement |

### Tool Details

**list_tables()**
- Purpose: Discover available tables in the database
- Example output: `['employees', 'departments']`

**describe_table(table_name)**
- Purpose: Get schema information and row count
- Example output:
  ```
  Table: employees
  Columns: id (INTEGER), name (TEXT), department_id (INTEGER), salary (REAL), hire_date (TEXT)
  Row count: 10
  ```

**query_database(query)**
- Purpose: Execute SELECT queries safely
- Safety checks:
  - ✅ Only SELECT queries allowed (blocks INSERT/UPDATE/DELETE/DROP/ALTER)
  - ✅ Automatic LIMIT 100 enforcement (adds if missing, caps if > 100)
  - ✅ Blocks dangerous keywords
- Example output: Formatted table with query results

## Architecture

### ReAct Loop

The agent follows a bounded ReAct pattern (max 10 steps):

```
1. THOUGHT: Reason about what to do next
2. ACTION: Choose a tool and parameters
3. OBSERVATION: Execute tool and observe result
4. Repeat until FINAL ANSWER
```

### Project Structure

```
SQL_Agent/
├── sqlagent/           # Main package
│   ├── __init__.py     # Package exports
│   ├── agent.py        # ReAct loop implementation 
│   ├── tools.py        # SQL tools with safety checks 
│   └── model.py        # LLM wrapper with retry logic 
├── tests/              # Test suite
│   ├── __init__.py
│   └── test_agent.py   # 6 comprehensive tests
├── app.py              # Interactive CLI
├── sample.db           # Sample database 
├── REFLECTION.md       # Design reflection 
├── trace_*.txt         # Example trace logs
└── README.md           # This file
```



## Example Trace

Here's a complete trace showing the agent answering "How many employees are in the database?":

```
=== Step 1 ===
THOUGHT: I need to first see what tables are available in the database to understand the schema.

ACTION:
{
  "tool_name": "list_tables",
  "parameters": {}
}

OBSERVATION: ['employees', 'departments']

=== Step 2 ===
THOUGHT: Now I can see there's an 'employees' table. To answer the question about the total count, I should query this table with a COUNT(*) operation.

ACTION:
{
  "tool_name": "query_database",
  "parameters": {
    "query": "SELECT COUNT(*) as total_employees FROM employees"
  }
}

OBSERVATION:
| total_employees |
|-----------------|
| 10              |

=== Step 3 ===
THOUGHT: The query result shows there are 10 employees in the database. I now have the answer.

FINAL ANSWER: There are **10 employees** in the database.
```

## Testing

Run the comprehensive test suite:

```bash
python tests/test_agent.py
```

Or using unittest:
```bash
python -m unittest tests/test_agent.py
```

**Test Coverage:**
1. ✅ Schema Discovery - list_tables()
2. ✅ Schema Discovery - describe_table()
3. ✅ Simple Aggregation - COUNT and AVG queries
4. ✅ Error Recovery - Dangerous queries blocked
5. ✅ Error Recovery - Invalid SQL handling
6. ✅ LIMIT Enforcement - Auto-add and capping

**Expected Output:** All 6 tests passing

## Trace Logs

The repository includes sample execution traces showing the full ReAct loop:
- `trace_count.txt` - Simple COUNT query
- `trace_aggregation.txt` - Complex AVG with JOIN
- `trace_sorting.txt` - TOP N with ORDER BY

These traces show the complete THOUGHT → ACTION → OBSERVATION → FINAL ANSWER pattern.

## Safety & Limitations

**Safety Features:**
- 🛡️ Only SELECT queries allowed (INSERT/UPDATE/DELETE/DROP/ALTER blocked)
- 🛡️ LIMIT 100 enforcement (prevents accidentally fetching huge datasets)
- 🛡️ Retry logic for API failures (exponential backoff: 1s, 2s, 4s)
- 🛡️ Structured tool execution (prevents arbitrary code execution)

**Known Limitations:**
1. Max 10 ReAct steps (prevents infinite loops)
2. Cannot modify database (SELECT-only)
3. LIMIT 100 cap (trade-off: safety vs. flexibility)
4. Single-database support (no cross-database queries)
5. No state persistence (conversation history not saved)

## Design Decisions

See [REFLECTION.md](REFLECTION.md) for detailed analysis of:
- Why simplicity over advanced features
- Prompt engineering strategy
- Safety trade-offs
- Failure modes observed
- Future improvement directions

## Project Structure

```
SQL_Agent/
├── .env.example        # API key template (copy to .env)
├── .gitignore         # Git ignore rules
├── README.md          # This file
├── REFLECTION.md      # Design reflection (283 words)
├── requirements.txt   # Python dependencies
├── sample.db          # Sample SQLite database
├── trace_*.txt        # Sample execution traces (3 files)
├── sqlagent/          # Main package (247 lines of code)
│   ├── __init__.py    # Package exports
│   ├── agent.py       # ReAct loop implementation (117 lines)
│   ├── tools.py       # SQL tools with safety (87 lines)
│   └── model.py       # LLM wrapper with retry (38 lines)
└── tests/             # Test suite
    ├── __init__.py
    └── test_agent.py  # 6 comprehensive tests
```



## Author

Assignment submission (November 2025)
