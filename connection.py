import urllib.request
import urllib.error

url = "https://mcp.firecrawl.dev/v2/mcp"
api_key = "fc-cc65960b6ead49549f28b4be0af224c6"  # Replace with your actual key

req = urllib.request.Request(
    url, 
    method="GET",
    headers={"Authorization": f"Bearer {api_key}"}
)

try:
    with urllib.request.urlopen(req, timeout=10) as response:
        print(f"✅ Connection established! Status: {response.status}")
except urllib.error.HTTPError as e:
    # Even an HTTP error (like 400 or 405) means the server was reached
    if e.code == 401:
        print("❌ Connection reached, but API key is invalid (401 Unauthorized).")
    else:
        print(f"✅ Connection established! Server responded with: {e.code} {e.reason}")
