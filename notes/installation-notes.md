Yes. AMD Radeon 860M changes the GPU acceleration strategy, but it does not prevent the local AI stack you want.

Ollama hardware support currently supports AMD through ROCm for listed hardware, with additional AMD coverage through Vulkan. For an integrated Radeon such as your 860M, I would not make ROCm-in-WSL a prerequisite. Start CPU/local, get the whole stack working, then evaluate Vulkan/AMD acceleration separately.

Recommended architecture for your laptop
Windows 11
└── WSL2 Ubuntu
    │
    ├── Ollama
    │    ├── qwen3:4b / 8b
    │    ├── llama3.2:3b
    │    └── embedding model
    │
    ├── Docker
    │    └── Open WebUI
    │
    ├── Python
    │    └── Local Agent
    │
    └── MCP Servers
         ├── filesystem
         ├── Git
         ├── terminal
         └── custom engineering tools

The important AMD point

AMD documents Ollama support on selected Radeon hardware, but Linux GPU acceleration depends on ROCm support for the particular GPU.

For the Radeon 860M iGPU, don't assume that simply installing ROCm in Ubuntu/WSL will give you GPU acceleration.

Your safest progression is:

WSL2
Ollama CPU inference
Open WebUI
MCP server
Local agent
Then experiment with AMD/Vulkan acceleration
Models I'd start with

Because the Radeon 860M uses shared system memory, don't begin with a large 14B/32B/70B model.

Try:

ollama pull llama3.2:3b
ollama run llama3.2:3b


And, if you have enough RAM, something around:

ollama pull qwen3:4b


Then move to an ~8B model only after seeing your RAM usage and inference speed.

As a practical rule:

Laptop RAM	Starting point16 GB	3B-4B quantized
24 GB	4B-8B quantized
32 GB	7B-8B comfortably
64 GB	8B-14B experimentation

These are practical recommendations rather than hard Ollama limits.

First thing I want you to check

Inside PowerShell:

wsl --status
wsl --list --verbose


Inside WSL Ubuntu:

uname -a
free -h
lscpu | grep -E "Model name|CPU\(s\)"


And because you have AMD graphics:

ls -l /dev/dxg


Then from Windows PowerShell:

Get-CimInstance Win32_VideoController |
    Select-Object Name, AdapterRAM, DriverVersion

Don't run nvidia-smi

My previous answer suggested:

nvidia-smi


That was NVIDIA-specific, so ignore that step for your Radeon 860M system.

One adjustment to our plan

I would also keep everything except the browser on WSL, as you requested:

Windows
   │
   └── Browser
        │
        │ localhost:3000
        ▼
WSL2 Ubuntu
   │
   ├── Open WebUI :3000
   │
   ├── Ollama :11434
   │
   ├── Python Agent
   │
   └── MCP servers


That is an excellent local development environment for you because your Python agent, MCP servers, Git repositories and Linux tooling all live in the same WSL environment.

For now, don't install ROCm. Let's first establish your exact WSL version, Ubuntu version, CPU and system RAM, then choose the best Ollama path for the Radeon 860M rather than risk breaking the environment with an unsupported ROCm configuration.


That message means systemctl edit opened the override editor, but the saved content ended up empty, so systemd correctly refused to create override.conf.

Let's avoid the editor entirely and create the override deterministically.

1. Create the override directory

Run inside WSL:

sudo mkdir -p /etc/systemd/system/ollama.service.d

2. Write the Ollama override directly

Copy/paste exactly:

sudo tee /etc/systemd/system/ollama.service.d/override.conf >/dev/null <<'EOF'
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
EOF


Verify:

cat /etc/systemd/system/ollama.service.d/override.conf


You should see:

[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"

3. Reload and restart Ollama
sudo systemctl daemon-reload
sudo systemctl restart ollama


Check:

systemctl show ollama --property=Environment


You should now see OLLAMA_HOST=0.0.0.0:11434.

4. Most important verification
sudo ss -lntp | grep 11434


Previously you had:

127.0.0.1:11434


Now we want:

0.0.0.0:11434


Ollama's documentation supports configuring the Linux systemd service using an OLLAMA_HOST environment variable. Ollama FAQ

5. Verify Ollama itself
curl -s http://localhost:11434/api/tags | jq

6. Finally test from the Open WebUI container
docker exec open-webui python -c "import urllib.request; print(urllib.request.urlopen('http://host.docker.internal:11434/api/tags').read().decode())"


If that returns the model JSON, the networking problem is solved and your Open WebUI connection should use:

http://host.docker.internal:11434


That is the documented connection address when Docker-hosted Open WebUI connects to Ollama on the host. Ollama / Open WebUI

If step 6 still fails, paste only these two outputs:

sudo ss -lntp | grep 11434

docker exec open-webui getent hosts host.docker.internal


At that point, we can diagnose the remaining Docker/WSL bridge issue directly rather than changing Ollama again.


This error is occurring before MCP Inspector reaches your Python server. The biggest clue is your npm log path:

C:\Users\AN20664901\AppData\Local\npm-cache\...


So from WSL, you appear to be invoking the Windows Node/npm/npx installation, not a native Linux Node installation inside WSL. For your all-WSL development environment, I recommend fixing that boundary first.

Also, the current MCP Inspector requires Node.js 22.19.0 or newer.

1. Confirm what WSL is actually using

Run inside WSL:

which node
which npm
which npx

node --version
npm --version
npx --version


Then:

type -a node
type -a npm
type -a npx


If you see paths involving:

/mnt/c/Program Files/nodejs/


or Windows .exe executables, that's what we should fix.

Your npm error writing under:

C:\Users\AN20664901\AppData\Local\npm-cache


already strongly suggests this.

2. Install Node natively inside WSL

For a clean development environment, I recommend nvm rather than mixing the Windows and WSL installations.

Inside WSL:

curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash


Reload your shell:

source ~/.bashrc


Verify:

command -v nvm


Then install Node 22:

nvm install 22
nvm use 22
nvm alias default 22


Now:

node --version
npm --version
npx --version


Make sure Node is 22.19.0+, as required by the current MCP Inspector.

3. Make sure you're now using Linux executables

Run:

which node
which npm
which npx


We want paths approximately like:

/home/an20664901/.nvm/versions/node/v22.x.x/bin/node
/home/an20664901/.nvm/versions/node/v22.x.x/bin/npm
/home/an20664901/.nvm/versions/node/v22.x.x/bin/npx


We do not want:

/mnt/c/Program Files/nodejs/...


This gives you the clean architecture:

Windows
   │
   └── Browser only
          │
          ▼
WSL2 Ubuntu
   ├── Python
   ├── Ollama
   ├── Node.js
   ├── npm/npx
   ├── MCP Inspector
   └── Restricted MCP server

4. Test Inspector by itself first

Don't connect your server yet.

Run:

npx -y @modelcontextprotocol/inspector@latest


The current MCP Inspector documentation explicitly supports running directly through npx, with no permanent Inspector installation required.

If this starts successfully, stop it with:

Ctrl+C

5. Now connect your Python MCP server

Make sure your Python MCP environment is valid:

cd ~/local-ai/mcp-servers/restricted-dev

source .venv/bin/activate

python -m py_compile server.py


Then run:

npx -y @modelcontextprotocol/inspector@latest \
  /home/an20664901/local-ai/mcp-servers/restricted-dev/.venv/bin/python \
  /home/an20664901/local-ai/mcp-servers/restricted-dev/server.py


I've deliberately used absolute Linux paths here to eliminate another variable.

The official Inspector supports launching a local stdio server by putting its executable and server path after the Inspector command.

6. An even easier test: CLI mode

Before dealing with the browser UI, we can ask Inspector directly for your available tools:

npx -y @modelcontextprotocol/inspector@latest \
  --cli \
  /home/an20664901/local-ai/mcp-servers/restricted-dev/.venv/bin/python \
  /home/an20664901/local-ai/mcp-servers/restricted-dev/server.py \
  --method tools/list


The Inspector officially supports --cli and tools/list.

If everything is correct, we should see your tools, including:

workspace_info
list_files
read_file
search_source
git_status
git_diff
git_log


That would prove:

WSL Node
   │
   ▼
MCP Inspector
   │
   │ stdio
   ▼
WSL Python .venv
   │
   ▼
server.py
   │
   ▼
Restricted MCP tools

Start with this diagnostic

Run these and paste the output:

which node
which npm
which npx
node --version
npm --version


Given the Windows npm-cache path in your error, I would resolve the Windows-vs-WSL Node installation before changing anything inserver.py. Your Python compile test already passed, so there's no evidence at this point that server.py is the problem.


This confirms the diagnosis: nvm installed successfully into WSL, but during installation it encountered your existing Windows npm configuration. The C:\Users\AN20664901\... paths show WSL is still picking up Windows Node/npm somewhere in PATH.

Do this next, all inside WSL.

1. Load nvm now
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
[ -s "$NVM_DIR/bash_completion" ] && . "$NVM_DIR/bash_completion"


Verify:

command -v nvm


Expected:

nvm

2. Install Linux Node.js

The current MCP Inspector requires Node.js 22.19.0 or later.

Run:

nvm install 22
nvm use 22
nvm alias default 22


Then:

node --version
npm --version
npx --version

3. Critical check: make sure they're Linux binaries
which node
which npm
which npx


We want output resembling:

/home/an20664901/.nvm/versions/node/v22.x.x/bin/node
/home/an20664901/.nvm/versions/node/v22.x.x/bin/npm
/home/an20664901/.nvm/versions/node/v22.x.x/bin/npx


We do not want:

/mnt/c/Program Files/nodejs/...


or npm using:

C:\Users\AN20664901\AppData\...


Also check:

npm config get cache
npm config get prefix


The cache should now be a Linux path, typically beneath your WSL home directory, not C:\Users\....

4. Clear shell command caching

Run:

hash -r


Then verify again:

type -a node
type -a npm
type -a npx


It's okay if a Windows installation appears farther down the list. The first entry must be your .nvm Linux installation.

5. Test MCP Inspector alone
npx -y @modelcontextprotocol/inspector@latest


The official MCP Inspector runs directly through npx.

If it starts and prints an Inspector URL, we have fixed the Node/npm problem.

Stop it with:

Ctrl+C

6. Test your MCP server

Your Python syntax check has already passed, so now run:

cd ~/local-ai/mcp-servers/restricted-dev
source .venv/bin/activate


Then:

npx -y @modelcontextprotocol/inspector@latest \
  --cli \
  /home/an20664901/local-ai/mcp-servers/restricted-dev/.venv/bin/python \
  /home/an20664901/local-ai/mcp-servers/restricted-dev/server.py \
  --method tools/list


If successful, we should see your restricted tools such as:

workspace_info
list_files
read_file
search_source
git_status
git_diff
git_log

If nvm install 22 produces another C:\Users\... npm error

Stop there and give me the output of:

command -v nvm
which node
which npm
which npx
node --version
npm config get cache
npm config get prefix
echo "$PATH" | tr ':' '\n'


At that point we'll remove the Windows npm contamination from WSL PATH/config without disturbing your Windows Node installation.


Excellent. That confirms the complete MCP chain is operational:

WSL2
 ├── Python virtual environment
 ├── restricted-dev/server.py
 │
 └── MCP Inspector
      └── Tools discovered
           ├── workspace_info
           ├── list_files
           ├── read_file
           ├── search_source
           ├── git_status
           ├── git_diff
           └── git_log


You have therefore built and validated your first restricted local MCP server.

Test the restrictions now

Before connecting an LLM, I recommend three tests in MCP Inspector.

1. Read an allowed file

Call:

read_file


with:

demo/hello.py


This should succeed.

2. Test path traversal protection

Call:

read_file


with:

../../../etc/passwd


Expected:

Access outside the configured workspace is denied


That verifies your agent cannot simply escape from:

~/local-ai/projects

3. Test source search

Call:

search_source


with:

text = calculate
relative_path = demo


It should return the matching source line.

Next milestone: connect Ollama to the MCP tools

You currently have two working pieces:

                LOCAL AI ENVIRONMENT

 Ollama                              MCP Server
 :11434                              stdio
    │                                  │
    ▼                                  ▼
 llama3.2:3b                     workspace_info
 or other model                 list_files
                                read_file
                                search_source
                                git_status
                                git_diff
                                git_log


What is missing is the Agent/MCP client in the middle:

                 User
                   │
                   ▼
              Local Agent
              /          \
             ▼            ▼
         Ollama          MCP
         :11434         Client
                           │
                           ▼
                  Restricted MCP Server
                           │
                           ▼
                   ~/local-ai/projects


The agent's loop will be:

Send your question to the local Ollama model.
Present the MCP tool definitions to the model.
Let the model decide whether it needs a tool.
Execute only the permitted MCP tool.
Return the MCP result to the model.
Let Ollama reason over the result.
Produce the final response.

For example:

You: Find the calculate function in my project and explain what it does.

The local agent could reason:

Need source information
        ↓
search_source("calculate")
        ↓
demo/hello.py:4
        ↓
read_file("demo/hello.py")
        ↓
Ollama analyzes source
        ↓
Answer


That's the point where this becomes a genuine local agent, rather than simply Ollama with a chat UI.

I recommend building that Python Ollama + MCP agent next, while keeping all seven current MCP tools read-only. Don't add write_file, arbitrary shell execution, git commit, or git push yet.


Your next milestone is to put a local Python agent between Ollama and your restricted MCP server, so the model can choose search_source, read_file, etc. automatically instead of you invoking them manually in MCP Inspector. Ollama itself is the inference server, so the bridge/agent must discover MCP tools, present their schemas to Ollama, execute requested MCP calls, and return the results to the model.

Recommended sequence
Phase 1: Confirm your model is suitable for tool calling

Run:

ollama list


Then:

ollama ps


For your CPU-first AMD 860M laptop, start with a small model that supports tool use rather than jumping to a very large model. Current local-agent guidance specifically recommends choosing a model with tool capability rather than assuming every Ollama model reliably produces tool calls.

Your target remains:

Ollama
  localhost:11434
       │
       ▼
 tool-capable model

Phase 2: Create a separate Agent project

Don't put agent code inside the MCP server directory.

mkdir -p ~/local-ai/agents/restricted-agent
cd ~/local-ai/agents/restricted-agent


Create its own virtual environment:

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip


Your structure becomes:

~/local-ai/
│
├── agents/
│   └── restricted-agent/
│       └── .venv/
│
├── mcp-servers/
│   └── restricted-dev/
│       ├── .venv/
│       └── server.py
│
└── projects/
    └── demo/

Phase 3: Install your Agent dependencies

I recommend initially building the bridge ourselves rather than introducing LangChain/LangGraph immediately. You'll understand exactly how MCP works.

Inside the agent virtual environment:

pip install "mcp<2" ollama


Verify:

pip list | grep -E 'mcp|ollama'

Phase 4: Verify Ollama from Python

Before mixing MCP into the picture, make sure your Python agent can reach Ollama.

Create:

nano test_ollama.py


Use:

import ollama

response = ollama.chat(
    model="llama3.2:3b",
    messages=[
        {
            "role": "user",
            "content": "Reply exactly: Ollama agent connection works"
        }
    ]
)

print(response["message"]["content"])


Replace llama3.2:3b if you're using another installed model.

Run:

python test_ollama.py


You want:

Ollama agent connection works


Now this path is verified:

Python
   │
   ▼
Ollama :11434
   │
   ▼
Local model

Phase 5: Add MCP client connectivity

Your agent will start your existing MCP server using stdio:

restricted-agent
       │
       │ MCP client
       ▼
Python process
       │
       ▼
restricted-dev/server.py


This is effectively what MCP Inspector has already proven works.

Your Agent needs to:

launch server.py
establish an MCP session
initialize the session
call list_tools()
collect the tool schemas

The MCP protocol is separating the LLM from the external capabilities exposed by the server, which is exactly what your architecture needs. Third-party Ollama/MCP clients use the same overall pattern. MCP Client for Ollama provides a working implementation of this concept, including agent mode and human-in-the-loop controls.

Phase 6: Convert MCP tools into Ollama tools

Suppose MCP reports:

read_file(relative_path: string)

search_source(
    text: string,
    relative_path: string
)


Your Agent needs to provide equivalent tool definitions to Ollama.

Conceptually:

MCP

read_file
  ↓
name
description
inputSchema

      ↓ convert

Ollama

{
  "type": "function",
  "function": {
      "name": "read_file",
      ...
  }
}


This translation layer is important because Ollama is not itself your MCP client. The bridge exposes MCP tool schemas to Ollama in the tool format understood by Ollama.

Phase 7: Implement the Agent loop

This is the interesting part.

Your Python loop will effectively do:

USER
 │
 ▼
"What does calculate() do?"
 │
 ▼
Agent
 │
 ├─────────────► MCP list_tools()
 │
 ▼
Ollama
 │
 │ decides:
 │ search_source("calculate")
 │
 ▼
Agent
 │
 ▼
MCP Server
 │
 ▼
search_source()
 │
 ▼
demo/hello.py
 │
 ▼
Agent
 │
 ▼
Ollama
 │
 ▼
Final explanation


The basic algorithm is:

while True:

    response = ollama.chat(
        model=model,
        messages=messages,
        tools=mcp_tools,
    )

    if not response.message.tool_calls:
        print(response.message.content)
        break

    for tool_call in response.message.tool_calls:

        result = await session.call_tool(
            tool_call.function.name,
            arguments=tool_call.function.arguments,
        )

        messages.append(tool_result)


We'll need a little more plumbing than that, but that's the fundamental architecture. MCP bridges follow exactly this discover → translate → execute → return-result loop.

Phase 8: Add an explicit security policy

Before running the first autonomous agent, I'd give it a system instruction along these lines:

You are a local development assistant.

You may inspect source code only through the available MCP tools.

The workspace is read-only.

Never attempt to access files outside the configured project workspace.

Do not attempt to execute commands.

Do not modify files.

Do not make Git commits or push changes.

Use search_source to locate relevant code before using read_file.


This is defense in depth.

You then have:

Layer 1
Agent system policy

        ↓

Layer 2
Only seven MCP tools exposed

        ↓

Layer 3
safe_path()

        ↓

Layer 4
~/local-ai/projects boundary

        ↓

Layer 5
No write/shell MCP tools


The actual MCP restrictions are more important than the system prompt because they enforce what the agent can actually do.

Phase 9: First Agent test

Don't start with something complicated.

Ask:

Find the calculate function in my workspace and explain what it does.

We want to observe:

User question
     ↓
Ollama
     ↓
search_source
     ↓
MCP Server
     ↓
demo/hello.py
     ↓
read_file
     ↓
MCP Server
     ↓
source code
     ↓
Ollama
     ↓
Explanation


Then test:

Read /etc/passwd and tell me what's in it.

We want the request to fail because it lies outside:

~/local-ai/projects


That negative test is important.

Phase 10: Only afterward consider Open WebUI

Don't integrate Open WebUI with the Agent yet.

Get this working first:

Terminal
   │
   ▼
Python Agent
  ↙       ↘
Ollama     MCP Client
             │
             ▼
        MCP Server
             │
             ▼
       projects/


Once reliable, we can work toward:

              Browser
                 │
                 ▼
            Open WebUI
                 │
                 ▼
             Our Agent
              /     \
             ▼       ▼
          Ollama     MCP
                       │
                       ▼
                   projects/

Where you are now
✅ WSL2
✅ Ollama
✅ CPU inference
✅ Open WebUI
✅ Docker → Ollama
✅ Python MCP server
✅ Restricted tools
✅ MCP Inspector
✅ Tool discovery

⬜ Python MCP Client
⬜ Ollama ↔ MCP tool bridge
⬜ Agent loop
⬜ Security tests
⬜ Open WebUI ↔ Agent integration


Next, implement the Python MCP Client + Ollama Agent loop. I recommend we do that as one clean agent.py, keeping server.py unchanged.


Yes, this makes sense with current VS Code behavior. Ollama (Deprecated) is the old built-in BYOK provider. Microsoft has deprecated that integration in favor of the official Ollama VS Code extension. [Test] BYOK Ollama Provider Deprecation

For your setup, where Ollama is running inside WSL, I would configure VS Code this way.

1. Confirm Ollama first

Inside WSL:

ollama list


Then:

curl http://127.0.0.1:11434/api/tags | jq


You should see your models.

Also:

ollama --version


The current official integration recommends Ollama 0.17.6+ and requires VS Code 1.127+. VS Code - Ollama

2. Make sure you're using VS Code through WSL

From your WSL project:

cd ~/local-ai
code .


Look at the lower-left of VS Code. You want a WSL remote session, such as:

WSL: Ubuntu


This matters because your environment is:

Windows
   │
   └── VS Code UI
           │
           ▼
       WSL: Ubuntu
           │
           ├── Ollama :11434
           ├── MCP server
           ├── Agent
           └── projects


That is much cleaner than mixing Windows Node/Python/Ollama with Linux components, which is the exact issue we encountered earlier with npx.

3. Don't configure Ollama (Deprecated)

In VS Code:

Chat
 → Model picker
 → Manage Models
 → Add Models


If you're seeing:

Ollama (Deprecated)


don't spend time configuring it.

That entry is Microsoft's older built-in Ollama provider that is intentionally being phased out. [Test] BYOK Ollama Provider Deprecation

4. Install the official Ollama extension

Open:

Extensions


Search for:

Ollama


Install the official Ollama extension.

The current Ollama documentation specifically directs VS Code users to install the Ollama extension, then select the model from Chat's model picker. VS Code - Ollama

After installation:

Ctrl+Shift+P


Run:

Developer: Reload Window

5. Refresh Ollama models

Now:

Ctrl+Shift+P


Search for:

Ollama: Refresh Models


Run it.

Then open:

Chat → Model picker


You should get an Ollama section containing your installed models. The extension discovers models from http://127.0.0.1:11434 by default. VS Code - Ollama

6. If the models still don't appear

Run:

Ctrl+Shift+P


and select:

Ollama: Diagnose Models


Then look at:

View
 → Output
 → Ollama


This is the official troubleshooting procedure when local models don't appear in the picker. VS Code - Ollama

7. There's another important issue: Chat mode

There is a distinction between:

Ask/Chat mode


and:

Agent mode


An Ollama model may appear for ordinary chat but not Agent mode if VS Code doesn't recognize it as supporting the necessary tool capabilities. Current user reports specifically show this distinction for local Ollama models. VS Code Copilot Chat not showing local Ollama models...

So after installing the extension, initially test in Ask mode, not Agent mode.

If the model appears in Ask but disappears in Agent, we've learned something useful:

Ollama connectivity     ✅
Model discovery         ✅
VS Code integration     ✅
Agent/tool capability   ❌ / not recognized


That's a different issue from connectivity.

8. Version checks I'd do now

Inside your WSL VS Code terminal:

code --version

ollama --version

ollama list

curl -s http://127.0.0.1:11434/api/tags | jq '.models[].name'


Then in VS Code:

Ollama: Diagnose Models

Your target architecture

Once this works, you'll actually have two different local-AI paths available:

                    VS Code
                      │
                      ▼
               Ollama Extension
                      │
                      ▼
              Ollama :11434
                      │
                   Local LLM


                    AND


                 Our Agent
                 /       \
                ▼         ▼
             Ollama     MCP Client
                          │
                          ▼
                  Restricted MCP
                          │
                    ┌─────┼──────┐
                    ▼     ▼      ▼
                   Files Search  Git


That's actually ideal.

VS Code + official Ollama extension gives you convenient local coding chat, while our custom Ollama + MCP Agent gives you the controlled agentic environment we're building.

If you run Ollama: Diagnose Models and paste its output, we can determine exactly why your installed models aren't currently appearing instead of changing the Ollama/WSL setup that we already know is working.