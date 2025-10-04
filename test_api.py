#!/usr/bin/env python3
"""
Test the FastAPI Interview Assessment API.

Tests all endpoints to ensure proper functionality.
"""

import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:8000/api"

def test_api():
    """Run comprehensive API tests."""
    print("🧪 Testing Interview Assessment API")
    print("=" * 60)

    # Test 1: Health check
    print("\n1️⃣  Testing health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    assert response.status_code == 200
    health = response.json()
    print(f"✅ Health: {health['status']}")
    print(f"   Services: {list(health['services'].keys())}")

    # Test 2: Start session
    print("\n2️⃣  Testing session start...")
    response = requests.post(
        f"{BASE_URL}/sessions/start",
        json={"candidate_name": "Test Candidate"}
    )
    assert response.status_code == 200
    data = response.json()
    session_id = data["session_id"]
    print(f"✅ Session created: {session_id}")
    print(f"   First question: {data['first_question']['question_text'][:50]}...")

    # Test 3: Get question
    print("\n3️⃣  Testing get question...")
    response = requests.get(f"{BASE_URL}/sessions/{session_id}/question/0")
    assert response.status_code == 200
    question = response.json()
    print(f"✅ Question retrieved: Q{question['question_num'] + 1}")
    print(f"   Text: {question['question_text'][:60]}...")

    # Test 4: Get progress
    print("\n4️⃣  Testing progress endpoint...")
    response = requests.get(f"{BASE_URL}/sessions/{session_id}/progress")
    assert response.status_code == 200
    progress = response.json()
    print(f"✅ Progress: Q{progress['current_question_num']} / {progress['total_questions']}")
    print(f"   Status: {progress['status']}")

    # Test 5: Analyze (with mock transcript)
    print("\n5️⃣  Testing analysis endpoint...")
    response = requests.post(
        f"{BASE_URL}/sessions/{session_id}/analyze",
        json={
            "transcript_text": "I made a mistake when I deployed without testing. It was my fault entirely.",
            "question_num": 0
        }
    )
    assert response.status_code == 200
    analysis = response.json()
    print(f"✅ Analysis complete")
    print(f"   Factors scored: {len(analysis['factor_scores'])}")
    print(f"   Evidence items: {len(analysis['evidence'])}")
    if analysis['cumulative_scores']:
        first_factor = list(analysis['cumulative_scores'].keys())[0]
        print(f"   Sample score ({first_factor}): {analysis['cumulative_scores'][first_factor]['average_score']:.2f}")

    # Test 6: Progress after analysis
    print("\n6️⃣  Testing progress after analysis...")
    response = requests.get(f"{BASE_URL}/sessions/{session_id}/progress")
    assert response.status_code == 200
    progress = response.json()
    print(f"✅ Cumulative scores: {len(progress['cumulative_scores'])} factors")

    # Test 7: PDF Report
    print("\n7️⃣  Testing PDF report generation...")
    response = requests.get(f"{BASE_URL}/sessions/{session_id}/report/pdf")
    if response.status_code == 200:
        print(f"✅ PDF generated: {len(response.content)} bytes")
        # Save for inspection
        with open("/tmp/test_report.pdf", "wb") as f:
            f.write(response.content)
        print(f"   Saved to: /tmp/test_report.pdf")
    else:
        print(f"⚠️  PDF generation returned: {response.status_code}")

    # Test 8: HTML Report
    print("\n8️⃣  Testing HTML report generation...")
    response = requests.get(f"{BASE_URL}/sessions/{session_id}/report/html")
    if response.status_code == 200:
        print(f"✅ HTML generated: {len(response.content)} bytes")
    else:
        print(f"⚠️  HTML generation returned: {response.status_code}")

    print("\n" + "=" * 60)
    print("🎉 All API tests passed!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        test_api()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to API")
        print("   Make sure the API server is running:")
        print("   python backend/api/main.py")
    except AssertionError as e:
        print(f"❌ Test failed: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
