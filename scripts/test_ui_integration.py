#!/usr/bin/env python3
"""
Test UI Integration with Backend Services.

Tests the actual UI methods to ensure they work correctly:
1. App initialization
2. Start interview
3. Process answer
4. Next question
5. Export session
"""

import asyncio
import sys
import os
from pathlib import Path
import tempfile
import logging
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from frontend.interview_app_enhanced import EnhancedInterviewApp

logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class UIIntegrationTest:
    """UI integration tester."""

    def __init__(self):
        """Initialize tester."""
        self.app = None
        self.session_id = None
        self.test_results = []

    def log_result(self, test_name: str, passed: bool, message: str = ""):
        """Log test result."""
        status = "✅" if passed else "❌"
        print(f"{status} {test_name}: {message}")
        self.test_results.append({
            'test': test_name,
            'passed': passed,
            'message': message
        })

    async def test1_initialize_app(self):
        """Test 1: Initialize application."""
        print("\n" + "="*80)
        print("TEST 1: INITIALIZE APPLICATION")
        print("="*80)

        try:
            self.app = EnhancedInterviewApp()

            # Check services
            stt_ok = self.app.stt_service is not None
            tts_ok = self.app.tts_service is not None
            agents_ok = self.app.agent_manager is not None
            scoring_ok = self.app.scoring_aggregator is not None

            print(f"\n   Service Status:")
            print(f"      STT Service: {'✓' if stt_ok else '✗'}")
            print(f"      TTS Service: {'✓' if tts_ok else '✗'}")
            print(f"      AgentManager: {'✓' if agents_ok else '✗'}")
            print(f"      ScoringAggregator: {'✓' if scoring_ok else '✗'}")

            all_ok = stt_ok and agents_ok and scoring_ok

            self.log_result(
                "App Initialization",
                all_ok,
                f"All services initialized" if all_ok else "Some services missing"
            )

            return all_ok

        except Exception as e:
            logger.error(f"App initialization failed: {e}", exc_info=True)
            self.log_result("App Initialization", False, str(e))
            return False

    async def test2_start_interview(self):
        """Test 2: Start interview."""
        print("\n" + "="*80)
        print("TEST 2: START INTERVIEW")
        print("="*80)

        candidate_name = "Test Candidate"
        print(f"   Starting interview for: {candidate_name}")

        try:
            result = await self.app.start_interview(candidate_name)
            session_id, question, audio, status, progress, timer = result

            if session_id:
                self.session_id = session_id
                print(f"\n   Results:")
                print(f"      Session ID: {session_id}")
                print(f"      Question: {question[:60]}...")
                print(f"      Status: {status}")
                print(f"      Timer: {timer}")

                self.log_result(
                    "Start Interview",
                    True,
                    f"Session {session_id} created"
                )
                return True
            else:
                self.log_result("Start Interview", False, "No session ID returned")
                return False

        except Exception as e:
            logger.error(f"Start interview failed: {e}", exc_info=True)
            self.log_result("Start Interview", False, str(e))
            return False

    async def test3_process_answer(self):
        """Test 3: Process answer."""
        print("\n" + "="*80)
        print("TEST 3: PROCESS ANSWER")
        print("="*80)

        if not self.session_id:
            self.log_result("Process Answer", False, "No session ID")
            return False

        # Create mock audio file
        print("   Creating mock audio file...")
        mock_audio = tempfile.NamedTemporaryFile(
            suffix='.wav',
            delete=False,
            mode='wb'
        )
        # Write minimal WAV header
        mock_audio.write(b'RIFF' + b'\x00'*4 + b'WAVE')
        mock_audio.close()

        # Use sample transcript
        sample_transcript = """
        I received feedback about my presentation being too technical.
        I took the feedback seriously and changed my approach to be
        more accessible to my audience.
        """

        print(f"   Using sample transcript: {sample_transcript[:60]}...")

        try:
            result = await self.app.process_answer(
                self.session_id,
                mock_audio.name,
                sample_transcript,
                0  # Question 0
            )

            transcript, radar_chart, trend_chart, scores_df, status = result

            print(f"\n   Results:")
            print(f"      Transcript: {transcript[:60]}...")
            print(f"      Scores table: {len(scores_df)} rows")
            print(f"      Status: {status}")

            success = len(transcript) > 0 and "complete" in status.lower()

            self.log_result(
                "Process Answer",
                success,
                f"Analysis {status}"
            )

            return success

        except Exception as e:
            logger.error(f"Process answer failed: {e}", exc_info=True)
            self.log_result("Process Answer", False, str(e))
            return False

        finally:
            # Cleanup mock audio
            try:
                os.remove(mock_audio.name)
            except:
                pass

    async def test4_next_question(self):
        """Test 4: Next question."""
        print("\n" + "="*80)
        print("TEST 4: NEXT QUESTION")
        print("="*80)

        if not self.session_id:
            self.log_result("Next Question", False, "No session ID")
            return False

        try:
            result = await self.app.next_question(self.session_id, 0)
            question, audio, progress, status = result

            print(f"\n   Results:")
            print(f"      Question 2: {question[:60]}...")
            print(f"      Status: {status}")

            success = len(question) > 0

            self.log_result(
                "Next Question",
                success,
                "Question 2 loaded successfully"
            )

            return success

        except Exception as e:
            logger.error(f"Next question failed: {e}", exc_info=True)
            self.log_result("Next Question", False, str(e))
            return False

    async def test5_export_session(self):
        """Test 5: Export session."""
        print("\n" + "="*80)
        print("TEST 5: EXPORT SESSION")
        print("="*80)

        if not self.session_id:
            self.log_result("Export Session", False, "No session ID")
            return False

        formats_to_test = ["JSON", "CSV"]

        all_passed = True
        for format_type in formats_to_test:
            print(f"\n   Testing {format_type} export...")

            try:
                file_path, status = await self.app.export_session(
                    self.session_id,
                    format_type
                )

                if file_path and os.path.exists(file_path):
                    file_size = os.path.getsize(file_path)
                    print(f"      ✅ {format_type}: {file_path} ({file_size} bytes)")

                    self.log_result(
                        f"Export {format_type}",
                        True,
                        f"{file_size} bytes exported"
                    )
                else:
                    print(f"      ❌ {format_type}: No file generated")
                    self.log_result(f"Export {format_type}", False, "No file")
                    all_passed = False

            except Exception as e:
                logger.error(f"{format_type} export failed: {e}", exc_info=True)
                self.log_result(f"Export {format_type}", False, str(e))
                all_passed = False

        return all_passed

    async def test6_visualization_generation(self):
        """Test 6: Visualization generation."""
        print("\n" + "="*80)
        print("TEST 6: VISUALIZATION GENERATION")
        print("="*80)

        try:
            # Test radar chart
            test_scores = {
                'admit_mistake': 6.5,
                'mind_change': 5.0,
                'feedback_acceptance': 7.2
            }

            radar_fig = self.app.generate_radar_chart(test_scores)
            print(f"   ✅ Radar chart generated")

            # Test trend chart
            test_questions = [
                {'humility_score': 6.5},
                {'humility_score': 7.0}
            ]

            trend_fig = self.app.generate_trend_chart(test_questions)
            print(f"   ✅ Trend chart generated")

            # Test scores dataframe
            scores_df = self.app.format_scores_dataframe(test_scores)
            print(f"   ✅ Scores DataFrame: {len(scores_df)} rows")

            self.log_result(
                "Visualization Generation",
                True,
                "All visualizations generated"
            )

            return True

        except Exception as e:
            logger.error(f"Visualization generation failed: {e}", exc_info=True)
            self.log_result("Visualization Generation", False, str(e))
            return False

    def print_summary(self):
        """Print test summary."""
        print("\n" + "="*80)
        print("UI INTEGRATION TEST SUMMARY")
        print("="*80)

        passed = sum(1 for r in self.test_results if r['passed'])
        total = len(self.test_results)

        for result in self.test_results:
            status = "✅" if result['passed'] else "❌"
            print(f"{status} {result['test']}: {result['message']}")

        print("\n" + "-"*80)
        print(f"TOTAL: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
        print("="*80)

        if passed == total:
            print("\n🎉 ALL UI TESTS PASSED!")
            print("\nThe UI integration is working:")
            print("  1. App initialization ✅")
            print("  2. Start interview ✅")
            print("  3. Process answer ✅")
            print("  4. Next question ✅")
            print("  5. Export session ✅")
            print("  6. Visualizations ✅")
        else:
            print(f"\n⚠️  {total - passed} test(s) failed")
            print("Check logs above for details")

    async def run_all_tests(self):
        """Run all UI integration tests."""
        print("\n" + "="*80)
        print("UI INTEGRATION TEST SUITE")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)

        # Test 1: Initialize app
        if not await self.test1_initialize_app():
            print("\n❌ App initialization failed - aborting")
            return

        # Test 2: Start interview
        if not await self.test2_start_interview():
            print("\n❌ Start interview failed - aborting")
            return

        # Test 3: Process answer
        await self.test3_process_answer()

        # Test 4: Next question
        await self.test4_next_question()

        # Test 5: Export session
        await self.test5_export_session()

        # Test 6: Visualizations
        await self.test6_visualization_generation()

        # Print summary
        self.print_summary()


def main():
    """Run UI integration tests."""
    tester = UIIntegrationTest()

    # Run async tests
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(tester.run_all_tests())


if __name__ == "__main__":
    main()
