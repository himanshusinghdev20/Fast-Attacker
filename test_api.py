"""
Direct Groq API Test — Streamlit ke bina
CMD mein run karo: python test_api.py
"""

# ───── Yahan apni keys daalo ─────────────────────────
GROQ_KEY = "apni_groq_key_yahan_paste_karo"
SERPER_KEY = "apna_serper_key_yahan_paste_karo"
# ─────────────────────────────────────────────────────

print("=" * 55)
print("  FactGuard AI — API Key Tester")
print("=" * 55)

# ── Test 1: groq package installed hai? ──────────────
print("\n[1/4] Groq package check...")
try:
    from groq import Groq
    print("      ✅ groq package installed")
except ImportError:
    print("      ❌ groq package NAHI mila!")
    print("      Fix: python -m pip install groq")
    exit()

# ── Test 2: Key format check ─────────────────────────
print("\n[2/4] Key format check...")
if not GROQ_KEY or GROQ_KEY == "apni_groq_key_yahan_paste_karo":
    print("      ❌ GROQ_KEY script mein paste nahi ki!")
    print("      Upar line 6 mein apni key daalo")
    exit()

key = GROQ_KEY.strip()
print(f"      Key length : {len(key)} characters")
print(f"      Key preview: {key[:8]}...{key[-4:]}")

if not key.startswith("gsk_"):
    print("      ❌ Key 'gsk_' se shuru nahi hoti — wrong key!")
else:
    print("      ✅ Format sahi hai (gsk_ prefix found)")

# ── Test 3: Actual API call ───────────────────────────
print("\n[3/4] Groq API live test...")
try:
    client = Groq(api_key=key)
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": "Say: API working!"}],
        max_tokens=10,
    )
    reply = response.choices[0].message.content
    print(f"      ✅ GROQ WORKING! Response: {reply}")
except Exception as e:
    print(f"      ❌ GROQ FAILED: {e}")
    print("\n      Possible fixes:")
    print("      1. console.groq.com pe jaake key delete karke NAYA banao")
    print("      2. Free tier limit check karo")

# ── Test 4: Serper API test ───────────────────────────
print("\n[4/4] Serper API live test...")
if not SERPER_KEY or SERPER_KEY == "apna_serper_key_yahan_paste_karo":
    print("      ⚠️  Serper key paste nahi ki, skip")
else:
    try:
        import requests
        r = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": SERPER_KEY.strip(), "Content-Type": "application/json"},
            json={"q": "test", "num": 1},
            timeout=10
        )
        if r.status_code == 200:
            print("      ✅ SERPER WORKING!")
        else:
            print(f"      ❌ Serper failed: HTTP {r.status_code} — {r.text[:100]}")
    except Exception as e:
        print(f"      ❌ Serper error: {e}")

print("\n" + "=" * 55)
print("  Test complete!")
print("=" * 55)
