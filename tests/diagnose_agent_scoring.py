#!/usr/bin/env python3
"""
Diagnostic script to examine actual agent outputs and understand scoring issues.

This will analyze one excellent answer and show:
1. What each agent is actually returning
2. The agent's justification
3. The evidence it found
4. Why the score is wrong
"""

import sys
import asyncio
import logging
from pathlib import Path

# Setup logging to see everything
logging.basicConfig(
    level=logging.INFO,
    format='%(name)s - %(levelname)s - %(message)s'
)

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.core.orchestration.agent_manager import AgentManager
from backend.core.scoring.aggregator import ScoringAggregator


async def diagnose_single_answer():
    """Diagnose scoring on a single excellent answer."""

    # Excellent answer that should score 8.5-9.0
    question = "Tell me about a time when you made a mistake at work. How did you handle it?"

    answer = """I made a critical error during a production deployment that caused 2 hours
    of downtime affecting 50,000 users. I immediately took full responsibility in the incident
    report and apologized to the affected teams and customers. I created a detailed post-mortem,
    implemented 3 new safeguards (automated rollback, staging environment testing, deployment
    checklist), trained the team on these processes, and we've had zero similar incidents in
    6 months. I learned that moving fast without proper checks isn't worth the risk, and
    I'm grateful my manager gave me the chance to fix this properly."""

    print("=" * 80)
    print("DIAGNOSTIC: EXCELLENT ANSWER ANALYSIS")
    print("=" * 80)
    print(f"\nQUESTION: {question}")
    print(f"\nANSWER: {answer}")
    print("\n" + "=" * 80)
    print("EXPECTED SCORE: 8.5-9.0")
    print("=" * 80)

    # Initialize services
    print("\nInitializing agents...")
    agent_manager = AgentManager(enable_caching=False)
    scoring_aggregator = ScoringAggregator()

    # Analyze the answer
    print("\nAnalyzing answer with all 10 agents...")
    agent_results = await agent_manager.analyze_all(
        question=question,
        transcript=answer
    )

    # Calculate aggregated score
    aggregated_scores = scoring_aggregator.calculate_humility_score(
        factor_results=agent_results,
        question_number=1,
        question_text=question
    )

    actual_score = aggregated_scores['humility_score']

    print("\n" + "=" * 80)
    print(f"ACTUAL SCORE: {actual_score:.2f}")
    print(f"ERROR: {abs(8.7 - actual_score):.2f} points off target")
    print("=" * 80)

    # Analyze each factor
    print("\n" + "=" * 80)
    print("FACTOR-BY-FACTOR ANALYSIS")
    print("=" * 80)

    critical_issues = []

    for factor_name, result in agent_results.items():
        score = result.get('score', 0)
        confidence = result.get('confidence', 0)
        justification = result.get('justification', 'No justification')

        # Check if inverted
        factor_config = ScoringAggregator.ALL_FACTORS.get(factor_name, {})
        is_inverted = factor_config.get('inverted', False)

        if is_inverted:
            inverted_score = 10.0 - score
            print(f"\n{factor_name.upper()} [INVERTED]:")
            print(f"  Detection: {score:.2f} → Humility: {inverted_score:.2f} (confidence: {confidence:.2f})")
        else:
            print(f"\n{factor_name.upper()}:")
            print(f"  Score: {score:.2f} (confidence: {confidence:.2f})")

        print(f"  Justification: {justification[:200]}...")

        # Identify critical issues
        if is_inverted:
            # For excellent answer with no negative behavior:
            # Detection should be 1.0-2.0 → Humility 8.0-9.0
            if score > 5.0:
                issue = f"❌ {factor_name}: Detected at {score:.2f} (should be 1-2 for no negative behavior)"
                critical_issues.append(issue)
                print(f"  {issue}")
            elif inverted_score < 7.0:
                issue = f"⚠️ {factor_name}: After inversion {inverted_score:.2f} (should be 8-9 for excellent)"
                critical_issues.append(issue)
                print(f"  {issue}")
            else:
                print(f"  ✓ {factor_name}: Correct detection")
        else:
            # For regular factors on excellent answer, should be 7.0-9.0
            if score < 6.5:
                issue = f"❌ {factor_name}: Score {score:.2f} too low for excellent answer (should be 7-9)"
                critical_issues.append(issue)
                print(f"  {issue}")
            else:
                print(f"  ✓ {factor_name}: Good score for excellent answer")

    # Summary
    print("\n" + "=" * 80)
    print("CRITICAL ISSUES SUMMARY")
    print("=" * 80)

    if critical_issues:
        print(f"\nFound {len(critical_issues)} critical issues:")
        for i, issue in enumerate(critical_issues, 1):
            print(f"{i}. {issue}")
    else:
        print("\n✓ No critical issues found - all factors scored appropriately")

    # Analyze aggregation
    print("\n" + "=" * 80)
    print("AGGREGATION ANALYSIS")
    print("=" * 80)

    factor_scores = aggregated_scores.get('factor_scores', {})

    high_performers = []
    low_performers = []

    for factor_name, factor_data in factor_scores.items():
        inverted_score = factor_data.get('score', 0)
        confidence = factor_data.get('confidence', 0)

        if inverted_score > 7.0 and confidence > 0.70:
            high_performers.append((factor_name, inverted_score, confidence))
        elif inverted_score < 3.0 and confidence > 0.70:
            low_performers.append((factor_name, inverted_score, confidence))

    print(f"\nHigh performers (score >7.0, conf >0.70): {len(high_performers)}")
    for name, score, conf in high_performers:
        print(f"  - {name}: {score:.2f} (conf: {conf:.2f})")

    print(f"\nLow performers (score <3.0, conf >0.70): {len(low_performers)}")
    for name, score, conf in low_performers:
        print(f"  - {name}: {score:.2f} (conf: {conf:.2f})")

    # Multi-factor boost/penalty analysis
    if len(high_performers) >= 3:
        print(f"\n✓ Should receive multi-factor BOOST ({len(high_performers)} high performers)")
    elif len(low_performers) >= 3:
        print(f"\n⚠️ Receiving multi-factor PENALTY ({len(low_performers)} low performers) - WRONG for excellent answer!")
    else:
        print(f"\n⚠️ Not enough factors to trigger boost/penalty")

    # Raw score vs adjusted
    raw_score = aggregated_scores.get('raw_score', 0)
    adjustment = actual_score - raw_score
    print(f"\nRaw score: {raw_score:.2f}")
    print(f"Adjustment: {adjustment:+.2f}")
    print(f"Final score: {actual_score:.2f}")

    print("\n" + "=" * 80)
    print("ROOT CAUSE ANALYSIS")
    print("=" * 80)

    # Identify root causes
    inverted_issues = [issue for issue in critical_issues if "brag_flag" in issue or "blame_shift" in issue or "know_it_all" in issue]
    regular_issues = [issue for issue in critical_issues if issue not in inverted_issues]

    print("\nRoot causes identified:")

    if inverted_issues:
        print(f"\n1. INVERTED FACTORS ({len(inverted_issues)} issues):")
        print("   Problem: Agents detecting at 7.0-7.4 instead of 1.0-2.0")
        print("   Impact: After inversion, scores become 2.6-3.0 instead of 8.0-9.0")
        print("   Solution needed: Make agents detect ABSENCE of negative behavior (1-2)")
        for issue in inverted_issues:
            print(f"   - {issue}")

    if regular_issues:
        print(f"\n2. REGULAR FACTORS ({len(regular_issues)} issues):")
        print("   Problem: Agents not scoring high enough on excellent answers")
        print("   Impact: Missing 7.0-9.0 scores that would boost overall score")
        print("   Solution needed: Make agents more generous on strong signals")
        for issue in regular_issues:
            print(f"   - {issue}")

    if len(low_performers) >= 2:
        print("\n3. AGGREGATION PENALTY:")
        print(f"   Problem: {len(low_performers)} low-scoring factors triggering penalty")
        print("   Impact: Excellent answer getting penalized instead of boosted")
        print("   Solution needed: Fix factor scores so penalty doesn't trigger")

    print("\n" + "=" * 80)
    print("END DIAGNOSTIC")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(diagnose_single_answer())
