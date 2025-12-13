from fastmcp import FastMCP
from playwright.async_api import async_playwright
import html2text
import os

# Create MCP server
mcp = FastMCP("Browser Puppet")


@mcp.tool()
async def browse_webpage(url: str) -> str:
    """
    Visit a URL and return its content formatted as Markdown.
    Useful for reading documentation, news, or error pages.
    """
    try:
        async with async_playwright() as p:
            # Launch headless browser
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            )
            page = await context.new_page()

            # Go to URL
            try:
                await page.goto(url, timeout=15000, wait_until="domcontentloaded")
            except Exception as timeout_err:
                return f"Timeout or error loading {url}: {str(timeout_err)}"

            # Get raw HTML
            html_content = await page.content()
            title = await page.title()

            await browser.close()

            # Convert to Markdown (html2text is sync but fast enough to run here)
            h = html2text.HTML2Text()
            h.ignore_links = False
            h.ignore_images = True
            h.body_width = 0
            markdown_content = h.handle(html_content)

            return f"--- Page Title: {title} ---\n\n{markdown_content}"

    except Exception as e:
        return f"Error browsing {url}: {str(e)}"


@mcp.tool()
async def take_screenshot(url: str, filename: str = "screenshot.png") -> str:
    """
    Visit a URL and save a visual screenshot to the disk.
    Useful for debugging UI or saving visual references.
    """
    try:
        # Ensure filename ends with png
        if not filename.endswith(".png"):
            filename += ".png"

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            # Go to URL
            await page.goto(url, timeout=15000, wait_until="networkidle")

            # Take screenshot
            # Get absolute path for clarity in response
            abs_path = os.path.abspath(filename)
            await page.screenshot(path=abs_path, full_page=True)
            await browser.close()

            return f"✅ Screenshot of '{url}' saved to '{abs_path}'"

    except Exception as e:
        return f"Error taking screenshot: {str(e)}"


@mcp.tool()
async def google_search(query: str) -> str:
    """
    Perform a Google search and return the top results snippets.
    """
    search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    # Since browse_webpage is now async, we must await it
    return await browse_webpage(search_url)


@mcp.prompt("browser_persona")
def read_prompt() -> str:
    return "I am a browser automation specialist. I can visit web pages and take screenshots."


@mcp.resource("config://version")
def get_version() -> str:
    return "1.0.0"


if __name__ == "__main__":
    mcp.run(transport="stdio")
