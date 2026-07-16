"""
Colony.OS — API Key Smoke Test
Verifies Anthropic (Opus + Sonnet) and Google AI (Flash-Lite) keys work.
Run with: uv run python test_keys.py
"""
import asyncio
import os
import sys
from dotenv import load_dotenv

# Load from project root .env
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "../../.env"))

ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_KEY    = os.getenv("GOOGLE_AI_API_KEY", "")

GREEN = "\033[92m"
RED   = "\033[91m"
AMBER = "\033[93m"
BLUE  = "\033[94m"
BOLD  = "\033[1m"
RESET = "\033[0m"

def ok(msg):  print(f"  {GREEN}✅ {msg}{RESET}")
def fail(msg): print(f"  {RED}❌ {msg}{RESET}")
def info(msg): print(f"  {BLUE}ℹ  {msg}{RESET}")

print(f"\n{BOLD}  🏛️  Colony.OS — Brain Stack Key Verification{RESET}")
print("  " + "─" * 48)


async def test_anthropic():
    """Test Claude Opus 4.6 and Sonnet 4.6."""
    try:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=ANTHROPIC_KEY)

        # Test CEO model (Opus)
        print(f"\n  {BOLD}Testing CEO — claude-opus-4-6{RESET}")
        try:
            resp = await client.messages.create(
                model="claude-opus-4-6",
                max_tokens=64,
                messages=[{"role": "user", "content": "Reply with exactly: COLONY_OS_CEO_OK"}],
            )
            reply = resp.content[0].text.strip()
            if "COLONY_OS_CEO_OK" in reply:
                ok(f"claude-opus-4-6 → {reply}")
            else:
                ok(f"claude-opus-4-6 responded (model live): {reply[:60]}")
        except Exception as e:
            # Try fallback model name
            if "model" in str(e).lower() or "not found" in str(e).lower():
                info(f"claude-opus-4-6 not found, trying claude-opus-4...")
                try:
                    resp = await client.messages.create(
                        model="claude-opus-4",
                        max_tokens=64,
                        messages=[{"role": "user", "content": "Reply with exactly: COLONY_OS_CEO_OK"}],
                    )
                    ok(f"claude-opus-4 (fallback) → {resp.content[0].text.strip()[:60]}")
                except Exception as e2:
                    fail(f"Opus failed: {e2}")
            else:
                fail(f"CEO model error: {e}")

        # Test Worker model (Sonnet)
        print(f"\n  {BOLD}Testing Worker — claude-sonnet-4-6{RESET}")
        try:
            resp = await client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=64,
                messages=[{"role": "user", "content": "Reply with exactly: COLONY_OS_WORKER_OK"}],
            )
            reply = resp.content[0].text.strip()
            if "COLONY_OS_WORKER_OK" in reply:
                ok(f"claude-sonnet-4-6 → {reply}")
            else:
                ok(f"claude-sonnet-4-6 responded (model live): {reply[:60]}")
        except Exception as e:
            if "model" in str(e).lower() or "not found" in str(e).lower():
                info(f"claude-sonnet-4-6 not found, trying claude-sonnet-4-5...")
                try:
                    resp = await client.messages.create(
                        model="claude-sonnet-4-5",
                        max_tokens=64,
                        messages=[{"role": "user", "content": "Reply exactly: COLONY_OS_WORKER_OK"}],
                    )
                    ok(f"claude-sonnet-4-5 (fallback) → {resp.content[0].text.strip()[:60]}")
                except Exception as e2:
                    fail(f"Sonnet failed: {e2}")
            else:
                fail(f"Worker model error: {e}")

    except ImportError:
        fail("anthropic package not installed — run: uv add anthropic")
    except Exception as e:
        fail(f"Anthropic connection error: {e}")


async def test_google():
    """Test Gemini Flash-Lite (Router + Memory)."""
    try:
        import google.generativeai as genai
        genai.configure(api_key=GOOGLE_KEY)

        print(f"\n  {BOLD}Testing Router/Memory — gemini-3.1-flash-lite{RESET}")

        # Try the model name, fall back gracefully
        model_names = [
            "gemini-3.1-flash-lite",
            "gemini-2.5-flash-lite",
            "gemini-2.0-flash-lite",
            "gemini-2.0-flash",
            "gemini-1.5-flash",
        ]

        for model_name in model_names:
            try:
                model = genai.GenerativeModel(model_name)
                resp = model.generate_content("Reply with exactly: COLONY_OS_ROUTER_OK")
                reply = resp.text.strip()
                if "COLONY_OS_ROUTER_OK" in reply:
                    ok(f"{model_name} → {reply}")
                else:
                    ok(f"{model_name} responded (model live): {reply[:60]}")
                break
            except Exception as e:
                if "not found" in str(e).lower() or "404" in str(e):
                    info(f"{model_name} → not available, trying next...")
                    continue
                else:
                    fail(f"{model_name} error: {e}")
                    break

    except ImportError:
        fail("google-generativeai not installed — run: uv add google-generativeai")
    except Exception as e:
        fail(f"Google AI connection error: {e}")


async def main():
    if not ANTHROPIC_KEY or "REPLACE" in ANTHROPIC_KEY:
        fail("ANTHROPIC_API_KEY not set in .env")
    else:
        await test_anthropic()

    if not GOOGLE_KEY or "REPLACE" in GOOGLE_KEY:
        fail("GOOGLE_AI_API_KEY not set in .env")
    else:
        await test_google()

    print(f"\n  {'─' * 48}")
    print(f"  {BOLD}Smoke test complete.{RESET}")
    print(f"  If models show as 'not found', the keys are valid")
    print(f"  but those specific model versions aren't released yet.")
    print(f"  The ceo_graph.py will be updated with the correct names.\n")


asyncio.run(main())
