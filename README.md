1. Why Did You Do This Project? (The Problem)
In traditional AI applications, when you send a prompt to a Large Language Model (LLM), the process is completely linear and stateless. If the LLM generates bad code, makes a syntax mistake, or experiences a hallucination, the application simply crashes or returns broken code to the user. There is no way for the system to verify its own work.

You built this project to solve that exact problem. Instead of blindly trusting the LLM's first output, you built an Autonomous AI Software Engineer that behaves like a real human developer: it writes the code, writes unit tests in parallel, runs the code in a secure environment to check for errors, and self-heals (fixes itself) if any tests fail—all without any human intervention.

2. What Is the Use of This Project? (The Real-World Value)
Automated Quality Assurance: It mimics an automated CI/CD (Continuous Integration/Continuous Deployment) pipeline, proving that AI can safely be used to generate software because the system enforces its own automated testing guardrails.

Resiliency and Fault Tolerance: It creates self-healing software workflows. If a background microservice breaks or throws an error, an agent like this can intercept the error trace, rewrite the patch, and redeploy it autonomously.

Cost and Latency Efficiency: By dividing a massive task into specialized independent nodes and running them concurrently, it reduces both API token costs and processing delays compared to using a single, massive monolithic prompt.

3. What Technologies Did You Use?
LangGraph: The core framework used to build the state machine. It allows you to create cyclic graphs where nodes can loop back to previous steps (essential for the self-healing cycle).

Python: The fundamental programming language used to build the backend logic and execute the runtime scripts.

ChatGroq & Llama 3.3: The artificial intelligence foundation model engine providing blazing-fast inference speeds.

Asyncio: A Python library used for writing concurrent code, enabling the parallel execution streams.

Subprocess: A built-in Python module used to spin up an isolated command-line shell environment to safely execute the generated scripts and read their exit codes.

Pydantic: Used to create strict, type-safe data schemas tracking the system’s state across the graph nodes.

Python-dotenv: Used to securely store and inject API credentials away from the public codebase.

4. What Is Happening Inside the Code? (Step-by-Step)
The engine coordinates all 5 major Agentic Design Patterns sequentially on a stateful canvas:

[User Input Task] 
       │
       ▼
 [Intent Router] ──(new_feature)──► [Parallel Factory] (Code & Tests generated at once)
       │                                     │
       ▼                                     ▼
[Direct Patch]                       [Execution Verifier Tool] ◄──┐
       │                                     │                    │
       ▼                                     ▼                    │ (if Fails)
     [END] ◄────────(if Passes)─────── [Evaluation Edge]          │
                                             │                    │
                                             └────────(Heal)──► [Healer Critic]
Step 1: Assessing the Intent (Routing Pattern)
When you pass a task (like building a factorial function) to the engine, it goes straight to the router_node. The system uses the LLM to inspect the prompt and dynamically categorize it as a 'new_feature' or a 'bug_fix'. It returns this decision as a string path.

Step 2: Concurrent Component Generation (Parallelization Pattern)
Because the router selected new_feature, the graph splits into two simultaneous streams using asyncio.gather:

Stream 1 (compile_code_stream): Instructs the model to write the clean, production-ready Python logic following strict formatting guidelines.

Stream 2 (compile_test_stream): Independently instructs the model to structure an aggressive unit test suite filled with assertions to stress-test edge cases.
Running these at the exact same millisecond drastically slashes your application's latency.

Step 3: Programmatic Assembly (Prompt Chaining Pattern)
Once both streams finish, the run_and_verify_node steps in. It takes the output from the code stream and sequentially chains (appends) the output from the test stream directly underneath it. It merges them into a single executable script file named runtime_target.py.

Step 4: Sandbox Execution (Tool Use Pattern)
The agent switches from thinking to doing. It leverages Python's subprocess.run() tool to launch a brand new command-line instance on your computer. It triggers python runtime_target.py inside that shell and waits to see what happens.

If the code is perfect and passes the tests, the script exits with code 0.

If a bug, syntax typo, or unexpected exception occurs, the script crashes and the tool captures the exact stderr traceback logs.

Step 5: The Evaluation & Self-Healing Cycle (Reflection / Critic Pattern)
The graph hits a conditional execution edge to inspect the tool results:

Success Path: If there were no errors, the agent prints a success message and directly terminates the pipeline (END).

Heal Path: If an execution error is detected, the graph routes the state to the healer_reflector_node. This Critic LLM is given the broken code alongside the exact terminal stack trace error log. It analyzes the failure, isolates the bug, rewrites a corrected code string, and pipes it right back into the Step 3 verification node to run the tests again.
