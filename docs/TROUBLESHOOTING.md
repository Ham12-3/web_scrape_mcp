# Troubleshooting Guide

Common errors and solutions when starting the MCP server.

## Common Startup Errors

### 1. ModuleNotFoundError / ImportError

**Error:**
```
ModuleNotFoundError: No module named 'fastapi'
ImportError: cannot import name 'X' from 'src.Y'
```

**Solution:**
```bash
# Install all dependencies
pip install -r requirements.txt

# If using virtual environment, activate it first
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Then install
pip install -r requirements.txt
```

### 2. Playwright Not Installed

**Error:**
```
playwright.sync_api.SyncPlaywright: Playwright not installed
```

**Solution:**
```bash
# Install Playwright browsers
playwright install chromium

# Or install all browsers
playwright install
```

### 3. Port Already in Use

**Error:**
```
ERROR:    [Errno 48] Address already in use
OSError: [WinError 10048] Only one usage of each socket address
```

**Solution:**

**Option 1: Kill the process using port 8000**
```bash
# Windows (PowerShell)
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:8000 | xargs kill -9
```

**Option 2: Change the port**
Edit `main.py`:
```python
uvicorn.run(
    server.app,
    host="0.0.0.0",
    port=8001,  # Change to different port
    log_level="info"
)
```

### 4. Python Path Issues

**Error:**
```
ModuleNotFoundError: No module named 'src'
```

**Solution:**

Make sure you're running from the project root:
```bash
# Should be in: web_scrape_mcp/
python main.py

# NOT from src/ directory
```

### 5. Missing Dependencies

**Error:**
```
ImportError: cannot import name 'BeautifulSoup' from 'bs4'
```

**Solution:**
```bash
pip install beautifulsoup4 lxml
```

### 6. Pydantic Version Issues

**Error:**
```
AttributeError: 'FieldInfo' object has no attribute 'default'
```

**Solution:**
```bash
# Install correct Pydantic version
pip install pydantic==2.5.0
```

### 7. Windows-Specific Issues

**Error:**
```
PermissionError: [WinError 5] Access is denied
```

**Solution:**
- Run terminal as Administrator
- Or change audit log path in `src/config.py` to a writable location

### 8. Configuration Errors

**Error:**
```
KeyError: 'allowed_domains'
AttributeError: 'NoneType' object has no attribute 'domain'
```

**Solution:**
Check `src/config.py` - make sure `EXAMPLE_DOMAINS` is properly defined:
```python
EXAMPLE_DOMAINS = [
    DomainConfig(
        domain="example.com",
        rate_limit_per_minute=10,
        requires_js=False,
        user_agent="default"
    )
]
```

## Step-by-Step Startup Checklist

### Before Starting:

1. **Check Python version:**
   ```bash
   python --version
   # Should be 3.8 or higher
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Playwright:**
   ```bash
   playwright install chromium
   ```

4. **Check configuration:**
   - Open `src/config.py`
   - Verify `EXAMPLE_DOMAINS` has at least one domain

5. **Check port availability:**
   ```bash
   # Windows
   netstat -ano | findstr :8000
   
   # Linux/Mac
   lsof -i :8000
   ```

### Starting the Server:

```bash
# From project root directory
python main.py
```

**Expected output:**
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

## Debug Mode

If you're still having issues, run with more verbose logging:

Edit `main.py`:
```python
uvicorn.run(
    server.app,
    host="0.0.0.0",
    port=8000,
    log_level="debug"  # Change to debug
)
```

## Verify Installation

Run this to check if everything is installed:

```python
# check_installation.py
try:
    import fastapi
    print("✅ FastAPI installed")
except ImportError:
    print("❌ FastAPI not installed")

try:
    import uvicorn
    print("✅ Uvicorn installed")
except ImportError:
    print("❌ Uvicorn not installed")

try:
    import playwright
    print("✅ Playwright installed")
except ImportError:
    print("❌ Playwright not installed")

try:
    from bs4 import BeautifulSoup
    print("✅ BeautifulSoup installed")
except ImportError:
    print("❌ BeautifulSoup not installed")

try:
    import pydantic
    print(f"✅ Pydantic installed (version: {pydantic.__version__})")
except ImportError:
    print("❌ Pydantic not installed")

try:
    import httpx
    print("✅ httpx installed")
except ImportError:
    print("❌ httpx not installed")
```

Run: `python check_installation.py`

## Common Runtime Errors

### Error: DOMAIN_NOT_ALLOWED

**When:** Trying to scrape a domain not in allow list

**Solution:** Add domain to `src/config.py`:
```python
EXAMPLE_DOMAINS = [
    DomainConfig(domain="your-domain.com", ...)
]
```

### Error: RATE_LIMIT_EXCEEDED

**When:** Too many requests to same domain

**Solution:** Wait a minute or increase rate limit in config

### Error: TIMEOUT

**When:** Page takes too long to load

**Solution:** Increase timeout in request or config

## Getting Help

If you're still stuck:

1. **Check the full error traceback** - look for the first error message
2. **Check Python version** - must be 3.8+
3. **Verify all dependencies** - run `check_installation.py`
4. **Check file structure** - make sure all files are in place
5. **Try clean install:**
   ```bash
   # Create fresh virtual environment
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   pip install -r requirements.txt
   playwright install chromium
   ```

## Still Not Working?

Share the **complete error message** including:
- The full traceback
- What command you ran
- Your Python version
- Your operating system

