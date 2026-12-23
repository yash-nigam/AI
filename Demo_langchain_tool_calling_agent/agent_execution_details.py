"""
Detailed execution printing for a LangChain V1 agent (create_agent).

Imported by Single_Tool_Call.py only when SHOW_EXECUTION_DETAILS = True.
Everything here takes the agent / model / prompt as arguments, so this file
does not import anything back from the script that uses it.

Contents:
  - print_agent_details(agent, model, system_prompt)  -> nodes, tools, graph
  - draw_detailed_graph(agent, model, system_prompt)  -> ASCII graph string
  - print_response_details(response)                  -> every message, step by step
"""


# ---------------------------------------------------------------------------
# Show every message in the agent's response, step by step.
# ---------------------------------------------------------------------------
def print_response_details(response) -> None:
    print("Response received from agent >> ")
    for i, msg in enumerate(response["messages"], start=1):
        if msg.type == "human":
            print(f"\n[{i}] HUMAN MESSAGE: {msg.content}")
        elif msg.type == "ai":
            print(f"\n[{i}] AI MESSAGE:")
            reasoning = msg.additional_kwargs.get("reasoning_content")
            if reasoning:
                print(f"    Reasoning : {reasoning}")
            for tc in msg.tool_calls:
                print(f"    Tool call : {tc['name']}({tc['args']})")
            if msg.content:
                print(f"    Content   : {msg.content}")
        elif msg.type == "tool":
            print(f"\n[{i}] TOOL MESSAGE ({msg.name}): {msg.content}")
    print()


# ---------------------------------------------------------------------------
# Inspect the agent object returned by create_agent.
# ---------------------------------------------------------------------------
def _tools_by_name(agent) -> dict:
    """The tools the agent's "tools" node can run, keyed by name."""
    try:
        return dict(agent.nodes["tools"].bound.tools_by_name)
    except Exception:
        return {}


def print_agent_details(agent, model: str, system_prompt: str) -> None:
    print("==== Agent details ====")
    # 1. What kind of object create_agent returned (a LangGraph compiled graph)
    print(f"Type          : {type(agent).__module__}.{type(agent).__name__}")
    print(f"Name          : {getattr(agent, 'name', None)}")
    print(f"Model         : {model}")
    # 2. The nodes in the graph (usually: __start__, model, tools)
    print(f"Nodes         : {list(agent.nodes)}")

    # 2a. Details of each node. agent.nodes gives the runtime node objects;
    #     agent.get_graph() gives the drawn graph, which knows the edges.
    graph = agent.get_graph()
    tool_names = list(_tools_by_name(agent))

    # What each node actually uses: the LLM for "model", the tools for "tools"
    def describe(node_name: str) -> str:
        if node_name == "model":
            return f"LLM {model}"
        if node_name == "tools":
            return f"tools {tool_names}"
        if node_name == "__end__":
            return "final answer returned to the user"
        return ""

    for name, node in agent.nodes.items():
        bound = getattr(node, "bound", None)
        print(f"\n  Node: {name}")
        print(f"    Runs          : {type(bound).__name__ if bound is not None else None}")
        if describe(name):
            print(f"    Uses          : {describe(name)}")
        print(f"    Triggered by  : {getattr(node, 'triggers', None)}")
        print(f"    Reads channels: {getattr(node, 'channels', None)}")
        for edge in graph.edges:
            if edge.source == name:
                kind = "conditional" if edge.conditional else "always"
                print(f"    Goes to       : {edge.target} ({kind}) -> {describe(edge.target)}")
    print()

    # 3. The tools the agent can call, as the model sees them
    tools = _tools_by_name(agent)
    if tools:
        for name, tool in tools.items():
            print(f"Tool          : {name}")
            print(f"  Description : {tool.description}")
            print(f"  Arguments   : {tool.args}")
    else:
        print("Tools         : (could not read the tools node)")

    # 4. The graph structure: how the nodes connect (model <-> tools loop)
    #    draw_ascii() only shows bare node names and drops the tools -> model
    #    arrow, so we draw a detailed version ourselves.
    try:
        print("\nGraph (detailed):")
        # print(agent.get_graph().draw_mermaid())
        # print(agent.get_graph().draw_ascii())
        print(draw_detailed_graph(agent, model, system_prompt))
    except Exception as e:
        print(f"Graph         : (could not draw: {e})")
    print("==== End of agent details ====\n")


# ---------------------------------------------------------------------------
# Draw the agent graph as ASCII, with the model, prompt, tools and conditions.
# ---------------------------------------------------------------------------
def draw_detailed_graph(agent, model: str, system_prompt: str) -> str:
    """Draw the agent graph with the model, prompt, tools and edge conditions."""

    # Collect the tools from the agent itself: name, arguments, description.
    tools_info = []
    for name, t in _tools_by_name(agent).items():
        args = ", ".join(f"{a}: {spec.get('type', '?')}" for a, spec in t.args.items())
        # Only the first line of the docstring, so multi-line descriptions
        # don't break the box drawing.
        summary = (t.description or "").strip().splitlines()[0] if t.description else ""
        tools_info.append((name, args, summary))

    def box(lines):
        w = max(len(l) for l in lines)
        edge = "+" + "-" * (w + 2) + "+"
        return [edge] + [f"| {l.ljust(w)} |" for l in lines] + [edge]

    prompt = system_prompt if len(system_prompt) <= 45 else system_prompt[:42] + "..."
    start_box = box(["__start__", "input  : {'messages': [HumanMessage(question)]}"])
    model_box = box([
        "model  (calls the LLM)",
        f"LLM    : {model}",
        f"prompt : {prompt}",
        "reads  : messages (whole conversation so far)",
        "writes : AIMessage (final answer OR tool_calls)",
    ])
    tool_lines = ["tools  (ToolNode: runs the requested tools)"]
    for name, args, desc in tools_info:
        tool_lines.append(f"tool   : {name}({args})")
        tool_lines.append(f"         \"{desc}\"")
    tool_lines.append("writes : ToolMessage (the tool's result)")
    tools_box = box(tool_lines)
    end_box = box(["__end__", "final AIMessage returned to user"])

    ind = "    "
    mid = ind + " " * (len(model_box[0]) // 2)  # column of the down arrows
    branch = "+-- NO tool_calls --> "
    names = ", ".join(n for n, _, _ in tools_info)

    # Each row is (text, kind). "loop" rows get the return line on the right.
    rows = [(ind + l, "plain") for l in start_box]
    rows += [(mid + "|  always", "plain"), (mid + "v", "plain")]
    rows += [(ind + model_box[0], "plain"), (ind + model_box[1], "into_model")]
    rows += [(ind + l, "loop") for l in model_box[2:]]
    rows += [(mid + "|", "loop")]
    rows += [(mid + "|" + " " * (len(branch) - 1) + end_box[0], "loop")]
    rows += [(mid + branch + end_box[1], "loop")]
    rows += [(mid + "|" + " " * (len(branch) - 1) + l, "loop") for l in end_box[2:]]
    rows += [(mid + "|", "loop"), (mid + f"|  HAS tool_calls ({names})", "loop"),
             (mid + "v", "loop")]
    rows += [(ind + tools_box[0], "loop"), (ind + tools_box[1], "out_of_tools")]
    rows += [(ind + l, "plain") for l in tools_box[2:]]

    back_label = " -- ToolMessage back to model "
    col = max(len(t) + (len(back_label) + 2 if k == "out_of_tools" else 3)
              for t, k in rows)

    out = []
    for text, kind in rows:
        if kind == "loop":
            out.append(text.ljust(col) + "|")
        elif kind == "into_model":
            out.append((text + " <").ljust(col, "-") + "+")
        elif kind == "out_of_tools":
            out.append((text + back_label).ljust(col, "-") + "+")
        else:
            out.append(text)
    return "\n".join(l.rstrip() for l in out)
