# Claude Code 🤖

**AI-Powered Coding Assistant with Real LLM Intelligence**

A production-ready AI coding assistant that uses Anthropic Claude or OpenAI GPT to plan, execute, and complete coding tasks. Features a beautiful React UI and powerful terminal interface.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## ✨ Features

### 🧠 Real AI Intelligence
- **Anthropic Claude** (Sonnet, Opus, Haiku)
- **OpenAI GPT** (GPT-4, GPT-4 Turbo, GPT-3.5)
- **Dynamic Provider Switching** - Change LLMs on-the-fly
- **Intelligent Planning** - Creates detailed execution plans
- **Smart Reflection** - Learns from errors and adapts

### 🎨 Beautiful UI
- **Modern React Interface** - Dark theme, smooth animations
- **Real-Time Streaming** - Watch execution happen live via WebSockets
- **Progress Tracking** - Visual indicators for each step
- **Dual Mode** - UI for development, Terminal for automation

### 🛠️ Powerful Tools
- **Bash Execution** - Run shell commands
- **File Operations** - Read, write, and manipulate files
- **Web Search** - Find information online
- **Grep Search** - Search through files
- **Todo Management** - Track tasks

### 🎯 Smart Skills System
- **Python Coding** - Best practices, type hints, error handling
- **Data Analysis** - Pandas, data cleaning, validation
- **Testing** - pytest, AAA pattern, mocking
- **Debugging** - Systematic debugging workflows

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/claude-code.git
cd claude-code
```

### 2. Install Dependencies

```bash
# Python dependencies
pip install -r requirements.txt

# Optional: Install LLM providers
pip install anthropic openai
```

### 3. Choose Your Interface

#### Option A: Beautiful UI (Recommended)

```bash
# One command starts everything!
./start.sh

# Opens at http://localhost:3000
```

#### Option B: Terminal Interface

```bash
# Interactive mode
python -m claude_code.main

# Single command
python -m claude_code.main "create a fibonacci calculator"

# With specific LLM
python -m claude_code.main --provider anthropic "create web scraper"
```

## 🎯 Usage Examples

### Using Anthropic Claude

```python
from claude_code import ClaudeCode
from claude_code.llm_providers import LLMProvider
import os

# Set API key
os.environ['ANTHROPIC_API_KEY'] = 'sk-ant-...'

# Create assistant
assistant = ClaudeCode(llm_provider=LLMProvider.ANTHROPIC)

# Execute request - Claude generates REAL working code!
assistant.run("create a web scraper that gets news headlines and saves to SQLite")
```

### Using OpenAI GPT

```python
os.environ['OPENAI_API_KEY'] = 'sk-...'

assistant = ClaudeCode(llm_provider=LLMProvider.OPENAI)
assistant.run("generate unit tests for my Python functions")
```

### Switching Providers Dynamically

```python
assistant = ClaudeCode()

# Use Claude for complex architecture
assistant.set_llm_provider(LLMProvider.ANTHROPIC)
assistant.run("design a microservices system")

# Switch to GPT for quick code generation
assistant.set_llm_provider(LLMProvider.OPENAI, model="gpt-3.5-turbo")
assistant.run("add docstrings to all functions")
```

## 📖 Documentation

- **[Quick Start Guide](docs/QUICKSTART.md)** - Get up and running
- **[LLM Integration](docs/LLM_INTEGRATION.md)** - Configure AI providers
- **[Frontend Setup](docs/FRONTEND_SETUP.md)** - React UI guide
- **[Architecture](docs/ARCHITECTURE.md)** - System design
- **[Skills Guide](docs/SKILLS.md)** - Using the skills system
- **[Troubleshooting](docs/TROUBLESHOOTING.md)** - Common issues
- **[Repository Structure](REPO_STRUCTURE.md)** - How files are organized

## 🏗️ Architecture

```
User Request → Orchestrator → LLM Provider → Planning Agent
                                                    ↓
                                           Execution Agent
                                                    ↓
                                              Reflection
```

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for details.

## 📦 Project Structure

```
claude-code/
├── claude_code/           # Main Python package
├── server.py             # FastAPI backend
├── frontend/             # React UI
├── docs/                 # Documentation
└── scripts/              # Utility scripts
```

See [REPO_STRUCTURE.md](REPO_STRUCTURE.md) for complete structure.

## 💡 Use Cases

- **Code Generation** - Create complete applications
- **Data Processing** - Analyze and transform data
- **Testing** - Generate comprehensive test suites
- **Documentation** - Add docs and type hints
- **Debugging** - Find and fix issues

## 📝 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Anthropic for Claude AI
- OpenAI for GPT models
- FastAPI and React communities

## ⭐ Star this repo if you find it useful!

---

**Built with ❤️ for developers by developers**