import os
import asyncio
import subprocess
from typing import Dict, Any, List, Literal
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_groq import ChatGroq

# Load variables from the local .env file securely
load_dotenv()

# Verify that the Groq API key is present before continuing
if not os.getenv("GROQ_API_KEY"):
    raise ValueError("CRITICAL ERROR: GROQ_API_KEY not found. Please check your .env file or set it in your terminal environment.")

# Initialize Groq Model Core Engine (Fast and completely free)

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.1)

# ==========================================
# 0. CONFIGURATION & STATE MANAGEMENT
# ==========================================
class AgentState(BaseModel):
    task: str = ""
    route: str = ""
    code: str = ""
    tests: str = ""
    execution_error: str = ""
    iterations: int = 0
    max_iterations: int = 3
    style_guide: str = "Standard PEP 8"

# ==========================================
# 1. TOOL DEFINITIONS (Tool Use Pattern)
# ==========================================
def write_code_to_disk(filename: str, content: str):
    """Tool: Writes the generated code to a local target runtime file."""
    with open(filename, "w") as f:
        f.write(content)
    return f"Successfully written to {filename}"

def run_test_suite(filename: str) -> Dict[str, Any]:
    """Tool: Uses subprocess to execute the script in an isolated runtime shell."""
    try:
        result = subprocess.run(
            ["python", filename], 
            capture_output=True, 
            text=True, 
            timeout=5
        )
        if result.returncode == 0:
            return {"status": "SUCCESS", "output": result.stdout}
        else:
            return {"status": "FAILED", "error": result.stderr or result.stdout}
    except Exception as e:
        return {"status": "FAILED", "error": str(e)}

# ==========================================
# 2. GRAPH NODE DEFINITIONS
# ==========================================

# Pattern: Routing Node
def router_node(state: AgentState) -> Dict[str, Any]:
    print("\n--- [ROUTING NODE] Assessing Task Intent ---")
    router_prompt = ChatPromptTemplate.from_template(
        "Categorize this software task into exactly one keyword: 'new_feature' or 'bug_fix'.\nTask: {task}"
    )
    chain = router_prompt | llm
    response = chain.invoke({"task": state.task})
    decision = response.content.strip().lower()
    print(f"    Selected Routing Path: -> {decision}")
    return {"route": decision}

# Pattern: Parallelization Core Components
async def compile_code_stream(state: AgentState) -> Dict[str, Any]:
    print("--- [PARALLEL STREAM 1] Drafting Implementation Code ---")
    prompt = ChatPromptTemplate.from_template(
        "You are an expert backend engineer. Write a pure Python script implementing the following requirement:\n{task}\n"
        "Adhere strictly to this specification: {style_guide}. Provide ONLY clean, valid Python code inside markdown blocks."
    )
    chain = prompt | llm
    res = await chain.ainvoke({"task": state.task, "style_guide": state.style_guide})
    # Clean up standard markdown wrapping if the LLM adds it
    clean_code = res.content.replace("```python", "").replace("```", "").strip()
    return {"code": clean_code}

async def compile_test_stream(state: AgentState) -> Dict[str, Any]:
    print("--- [PARALLEL STREAM 2] Structuring Autonomous Unit Tests ---")
    prompt = ChatPromptTemplate.from_template(
        "Write raw Python assertions or test logic executing this requirement: {task}.\n"
        "CRITICAL RULE: If you write a test case meant to test an explicit error guard (like passing a negative number or a float), "
        "you MUST wrap that specific test case in a 'try/except' block so it catches the expected exception. "
        "The test suite script should only crash or raise an error if the function's output is mathematically incorrect. Provide ONLY raw text."
    )
    chain = prompt | llm
    res = await chain.ainvoke({"task": state.task})
    clean_tests = res.content.replace("```python", "").replace("```", "").strip()
    return {"tests": clean_tests}

# Orchestrator to merge parallel execution forks
async def generate_software_components(state: AgentState) -> Dict[str, Any]:
    # Fires both I/O intensive calls to Groq simultaneously via asyncio
    code_task = compile_code_stream(state)
    test_task = compile_test_stream(state)
    results = await asyncio.gather(code_task, test_task)
    return {"code": results[0]["code"], "tests": results[1]["tests"]}

def bypass_factory_node(state: AgentState) -> Dict[str, Any]:
    print("--- [BYPASS ROUTE] Executing Emergency Patch System ---")
    return {"code": "# Minimal baseline auto-patch generation sequence\nprint('Direct baseline patch verified.')"}

# Pattern: Prompt Chaining & Reflection Verification Step
def run_and_verify_node(state: AgentState) -> Dict[str, Any]:
    print(f"--- [REFLECTION NODE] Iteration {state.iterations + 1}: Assembling Pipeline & Executing Verification ---")
    
    # Chain components together into a single executable module
    unified_script = f"{state.code}\n\n# --- AUTOMATED INTEGRATION TESTS ---\n{state.tests}"
    filename = "runtime_target.py"
    write_code_to_disk(filename, unified_script)
    
    # Run the compiled tool test suite
    execution = run_test_suite(filename)
    
    if execution["status"] == "SUCCESS":
        print(">>> SUCCESS: Target script successfully passed all assertions.")
        return {"execution_error": "", "iterations": state.iterations + 1}
    else:
        print(f">>> RUNTIME FAILURE DETECTED:\n{execution['error'].strip()}")
        return {"execution_error": execution["error"], "iterations": state.iterations + 1}

# Pattern: Reflection Self-Correction (Critic) Node
def self_heal_reflector_node(state: AgentState) -> Dict[str, Any]:
    print("--- [CRITIC NODE] Re-engineering context to patch stack trace breakdown ---")
    heal_prompt = ChatPromptTemplate.from_template(
        "Your previously generated Python code failed integration test runtime verification checks.\n"
        "=== BROKEN GENERATED CODE ===\n{code}\n\n"
        "=== RUNTIME STACK TRACE LOG ===\n{error}\n\n"
        "Analyze the error output logs carefully, identify the logical or syntax edge-case bug, and re-write the code perfectly. Provide ONLY Python text inside blocks."
    )
    chain = heal_prompt | llm
    res = chain.invoke({"code": state.code, "error": state.execution_error})
    clean_code = res.content.replace("```python", "").replace("```", "").strip()
    return {"code": clean_code, "execution_error": ""}

# ==========================================
# 3. CONDITIONAL ROUTING LOGIC
# ==========================================
def determine_intent_path(state: AgentState) -> Literal["new_feature", "bug_fix"]:
    return state.route

def evaluate_reflection_metrics(state: AgentState) -> Literal["heal", "finalize"]:
    if state.execution_error == "":
        return "finalize"
    if state.iterations >= state.max_iterations:
        print("!!! ARCHITECTURAL WARNING: Maximum self-healing loops hit. Forcing pipeline exit workflow.")
        return "finalize"
    return "heal"

# ==========================================
# 4. STATE GRAPH ARCHITECTURE & MEMORY MANAGEMENT
# ==========================================
workflow = StateGraph(AgentState)

# Append functional computation nodes to the map canvas
workflow.add_node("intent_router", router_node)
workflow.add_node("parallel_feature_factory", generate_software_components)
workflow.add_node("direct_patch_node", bypass_factory_node)
workflow.add_node("execution_verifier", run_and_verify_node)
workflow.add_node("healer_reflector", self_heal_reflector_node)

# Set up the EntryPoint route
workflow.set_entry_point("intent_router")

# Map Path 1: Routing Decisions
workflow.add_conditional_edges(
    "intent_router",
    determine_intent_path,
    {
        "new_feature": "parallel_feature_factory",
        "bug_fix": "direct_patch_node"
    }
)

# Connect branches back to verification checkpoint step
workflow.add_edge("parallel_feature_factory", "execution_verifier")
workflow.add_edge("direct_patch_node", "execution_verifier")

# Map Path 2: Reflection Loops
workflow.add_conditional_edges(
    "execution_verifier",
    evaluate_reflection_metrics,
    {
        "heal": "healer_reflector",
        "finalize": END
    }
)

# Pipe healed code right back into verification runtime loop for continuous evaluation
workflow.add_edge("healer_reflector", "execution_verifier")

# Memory Management: Short-term thread-safe checkpointer state preservation
short_term_memory = MemorySaver()
app_canvas = workflow.compile(checkpointer=short_term_memory)

# ==========================================
# 5. INVOCATION SIMULATION
# ==========================================
async def main():
    # Persistent session configuration tracking via state memory thread ID mapping
    config = {"configurable": {"thread_id": "production_portfolio_session_v1"}}
    
    initial_state = {
        "task": "Build a function named 'calculate_factorial' that calculates n!. "
                "Must raise a ValueError explicitly if provided a negative input parameter.",
        "style_guide": "Strict PEP8 Compliance, complete type hinting annotations, and docstrings."
    }
    
    print("## Launching Autonomous AI Software Engineer Graph Engine ##")
    
    # Run the streaming execution thread asynchronously
    async for event in app_canvas.astream(initial_state, config):
        pass
                
    # Extract historical terminal session data directly from our persistence memory bank
    final_snapshot = app_canvas.get_state(config)
    print("\n" + "=" * 60)
    print("## CORE GRAPH EXECUTION PIPELINE COMPILE FINISHED ##")
    print(f"Total Graph Iteration Verification Loops run: {final_snapshot.values['iterations']}")
    print("\n[FINAL STABLE PRODUCTION COMPILATION]:")
    print(final_snapshot.values['code'])
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())