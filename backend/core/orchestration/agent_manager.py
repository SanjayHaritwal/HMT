"""
Enhanced Agent Manager for orchestrating all 10 humility factor scoring agents.

Features:
- All 10 factor agents registered
- Parallel execution with intelligent grouping
- Health checking and monitoring
- Result validation
- LLM response caching
- Performance tracking
- Enhanced error handling with retries
"""

import logging
import asyncio
import time
import hashlib
import json
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict
from datetime import datetime, timedelta

# Import all factor agents
from backend.core.agents.factor_agents.admit_mistake import AdmitMistakeAgent
from backend.core.agents.factor_agents.mind_change import MindChangeAgent
from backend.core.agents.factor_agents.share_credit import ShareCreditAgent
from backend.core.agents.factor_agents.learner_mindset import LearnerMindsetAgent
from backend.core.agents.factor_agents.feedback_acceptance import FeedbackAcceptanceAgent
from backend.core.agents.factor_agents.support_growth import SupportGrowthAgent
from backend.core.agents.factor_agents.praise_handling import PraiseHandlingAgent
from backend.core.agents.factor_agents.brag_flag import BragFlagAgent
from backend.core.agents.factor_agents.blame_shift import BlameShiftAgent
from backend.core.agents.factor_agents.know_it_all import KnowItAllAgent

logger = logging.getLogger(__name__)


class AgentHealthMonitor:
    """Monitor agent health, success rates, and performance."""
    
    def __init__(self):
        self.success_count = defaultdict(int)
        self.failure_count = defaultdict(int)
        self.total_time = defaultdict(float)
        self.call_count = defaultdict(int)
        self.last_check = {}
        
    def record_success(self, agent_name: str, execution_time: float):
        """Record successful agent execution."""
        self.success_count[agent_name] += 1
        self.call_count[agent_name] += 1
        self.total_time[agent_name] += execution_time
        self.last_check[agent_name] = datetime.now()
    
    def record_failure(self, agent_name: str):
        """Record failed agent execution."""
        self.failure_count[agent_name] += 1
        self.call_count[agent_name] += 1
        self.last_check[agent_name] = datetime.now()
    
    def get_success_rate(self, agent_name: str) -> float:
        """Get success rate for an agent (0.0-1.0)."""
        total = self.call_count.get(agent_name, 0)
        if total == 0:
            return 1.0  # Assume healthy if never called
        return self.success_count.get(agent_name, 0) / total
    
    def get_avg_time(self, agent_name: str) -> float:
        """Get average execution time in seconds."""
        count = self.success_count.get(agent_name, 0)
        if count == 0:
            return 0.0
        return self.total_time.get(agent_name, 0.0) / count
    
    def is_healthy(self, agent_name: str, min_success_rate: float = 0.7) -> bool:
        """Check if agent is healthy based on success rate."""
        return self.get_success_rate(agent_name) >= min_success_rate
    
    def get_stats(self, agent_name: str) -> Dict:
        """Get comprehensive stats for an agent."""
        return {
            'calls': self.call_count.get(agent_name, 0),
            'successes': self.success_count.get(agent_name, 0),
            'failures': self.failure_count.get(agent_name, 0),
            'success_rate': self.get_success_rate(agent_name),
            'avg_time_ms': self.get_avg_time(agent_name) * 1000,
            'last_check': self.last_check.get(agent_name),
        }


class LRUCache:
    """Simple LRU cache for LLM responses."""
    
    def __init__(self, max_size: int = 100, ttl_seconds: int = 3600):
        self.cache = {}
        self.access_times = {}
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
    
    def _is_expired(self, key: str) -> bool:
        """Check if cache entry is expired."""
        if key not in self.access_times:
            return True
        age = (datetime.now() - self.access_times[key]).total_seconds()
        return age > self.ttl_seconds
    
    def _evict_lru(self):
        """Evict least recently used item."""
        if not self.access_times:
            return
        lru_key = min(self.access_times.items(), key=lambda x: x[1])[0]
        del self.cache[lru_key]
        del self.access_times[lru_key]
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value if exists and not expired."""
        if key in self.cache and not self._is_expired(key):
            self.access_times[key] = datetime.now()
            return self.cache[key]
        elif key in self.cache:
            # Expired - remove
            del self.cache[key]
            del self.access_times[key]
        return None
    
    def put(self, key: str, value: Any):
        """Put value in cache."""
        # Evict if at capacity
        if len(self.cache) >= self.max_size and key not in self.cache:
            self._evict_lru()
        
        self.cache[key] = value
        self.access_times[key] = datetime.now()
    
    def clear(self):
        """Clear all cache entries."""
        self.cache.clear()
        self.access_times.clear()
    
    def stats(self) -> Dict:
        """Get cache statistics."""
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'ttl_seconds': self.ttl_seconds,
        }


class AgentManager:
    """
    Enhanced orchestrator for all 10 humility factor scoring agents.
    
    Features:
    - All 10 factor agents initialized
    - Parallel execution with intelligent grouping
    - Health monitoring and success rate tracking
    - Result validation
    - LLM response caching
    - Performance monitoring
    - Enhanced error handling with retries
    """
    
    # Agent execution groups (by expected processing time)
    AGENT_GROUPS = {
        'fast': ['brag_flag', 'blame_shift', 'know_it_all'],  # Pattern-heavy, fast
        'medium': ['admit_mistake', 'mind_change', 'share_credit', 'praise_handling'],
        'slow': ['learner_mindset', 'feedback_acceptance', 'support_growth'],  # More complex analysis
    }
    
    def __init__(self, enable_caching: bool = True, cache_size: int = 100):
        """
        Initialize the enhanced agent manager.
        
        Args:
            enable_caching: Enable LLM response caching
            cache_size: Maximum cache size
        """
        self.agents = {}
        self.health_monitor = AgentHealthMonitor()
        self.enable_caching = enable_caching
        self.cache = LRUCache(max_size=cache_size) if enable_caching else None
        
        # Performance tracking
        self.total_analyses = 0
        self.total_time = 0.0
        
        # Initialize all agents
        self._initialize_agents()
        
        logger.info(f"AgentManager initialized with {len(self.agents)} agents, "
                   f"caching={'enabled' if enable_caching else 'disabled'}")
    
    def _initialize_agents(self):
        """Initialize all 10 factor agents."""
        logger.info("Initializing all 10 factor agents...")
        
        agent_classes = [
            ('admit_mistake', AdmitMistakeAgent),
            ('mind_change', MindChangeAgent),
            ('share_credit', ShareCreditAgent),
            ('learner_mindset', LearnerMindsetAgent),
            ('feedback_acceptance', FeedbackAcceptanceAgent),
            ('support_growth', SupportGrowthAgent),
            ('praise_handling', PraiseHandlingAgent),
            ('brag_flag', BragFlagAgent),
            ('blame_shift', BlameShiftAgent),
            ('know_it_all', KnowItAllAgent),
        ]
        
        for agent_name, AgentClass in agent_classes:
            try:
                agent = AgentClass()
                self.agents[agent_name] = agent
                logger.info(f"✓ Initialized {agent_name} agent")
            except Exception as e:
                logger.error(f"✗ Failed to initialize {agent_name} agent: {e}", exc_info=True)
        
        if not self.agents:
            raise RuntimeError("Failed to initialize any agents!")
        
        logger.info(f"Successfully initialized {len(self.agents)}/10 agents")
    
    async def analyze_all(
        self,
        question: str,
        transcript: str,
        use_cache: bool = True,
        max_retries: int = 2
    ) -> Dict[str, Dict]:
        """
        Analyze transcript with all available agents in parallel.
        
        Args:
            question: Interview question asked
            transcript: Candidate's response transcript
            use_cache: Use cached results if available
            max_retries: Maximum retry attempts per agent
            
        Returns:
            Dict mapping agent_name -> result dict
        """
        start_time = time.time()
        self.total_analyses += 1

        logger.info(f"="*60)
        logger.info(f"AGENT MANAGER: Starting analysis #{self.total_analyses}")
        logger.info(f"   Agents: {len(self.agents)}")
        logger.info(f"   Question: {question[:60]}...")
        logger.info(f"   Transcript: {transcript[:100]}...")
        logger.info(f"   Use cache: {use_cache}")

        # Check cache
        cache_key = None
        if self.enable_caching and use_cache:
            cache_key = self._generate_cache_key(question, transcript)
            cached = self.cache.get(cache_key)
            if cached:
                logger.info("✓ Cache hit - returning cached results")
                return cached
            else:
                logger.info("✗ Cache miss - running full analysis")

        # Execute agents in groups for optimal parallelization
        logger.info(f"Executing {len(self.agents)} agents in parallel...")
        results = await self._execute_agents_grouped(
            question, transcript, max_retries
        )
        logger.info(f"✓ Agent execution complete: {len(results)} results")

        # Validate results
        logger.info("Validating agent results...")
        validated_results = self._validate_results(results)
        logger.info(f"✓ Validation complete: {len(validated_results)} valid results")

        # Cache results
        if self.enable_caching and cache_key:
            self.cache.put(cache_key, validated_results)
            logger.info("✓ Results cached for future use")

        # Track performance
        elapsed = time.time() - start_time
        self.total_time += elapsed

        logger.info(f"✓ Analysis complete in {elapsed:.2f}s")
        logger.info(f"   Success rate: {len(validated_results)}/{len(self.agents)} agents")
        logger.info(f"="*60)

        return validated_results
    
    async def _execute_agents_grouped(
        self,
        question: str,
        transcript: str,
        max_retries: int
    ) -> Dict[str, Dict]:
        """
        Execute ALL agents in parallel for maximum speed.

        With gpt-4o-mini (fast model), we can run all agents simultaneously
        instead of grouping them. This reduces total time from ~6s to ~2-3s.
        """
        all_results = {}

        # Get all available agents
        available_agents = list(self.agents.keys())

        if not available_agents:
            logger.warning("No agents available for execution")
            return all_results

        logger.info(f"Executing ALL {len(available_agents)} agents in parallel...")

        # Create tasks for ALL agents at once
        tasks = [
            self._execute_agent_with_retry(
                agent_name, question, transcript, max_retries
            )
            for agent_name in available_agents
        ]

        # Execute ALL agents in parallel simultaneously
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect results
        for agent_name, result in zip(available_agents, results):
            if isinstance(result, Exception):
                logger.error(f"Agent {agent_name} failed: {result}")
                self.health_monitor.record_failure(agent_name)
            elif isinstance(result, dict):
                all_results[agent_name] = result
                logger.info(f"✓ {agent_name} completed successfully")

        logger.info(f"✓ Parallel execution complete: {len(all_results)}/{len(available_agents)} agents succeeded")
        return all_results
    
    async def _execute_agent_with_retry(
        self,
        agent_name: str,
        question: str,
        transcript: str,
        max_retries: int
    ) -> Dict:
        """
        Execute single agent with retry logic.
        
        Args:
            agent_name: Name of agent to execute
            question: Interview question
            transcript: Response transcript
            max_retries: Maximum retry attempts
            
        Returns:
            Agent result dict
            
        Raises:
            Exception: If all retries exhausted
        """
        agent = self.agents[agent_name]
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                start_time = time.time()
                
                # Execute agent
                result = await agent.analyze(question, transcript)
                
                # Record success
                elapsed = time.time() - start_time
                self.health_monitor.record_success(agent_name, elapsed)

                # PRODUCTION: Log slow agents (60s threshold for reasoning model)
                # gpt-5-mini may take 5-10 minutes for complex reasoning
                if elapsed > 60.0:
                    logger.warning(
                        f"Slow agent detected: {agent_name} took {elapsed:.2f}s"
                    )
                
                return result
                
            except Exception as e:
                last_error = e
                logger.warning(
                    f"Agent {agent_name} attempt {attempt + 1}/{max_retries + 1} failed: {e}"
                )
                
                # Exponential backoff
                if attempt < max_retries:
                    await asyncio.sleep(0.5 * (2 ** attempt))
        
        # All retries exhausted
        self.health_monitor.record_failure(agent_name)
        raise last_error
    
    def _generate_cache_key(self, question: str, transcript: str) -> str:
        """Generate cache key from question and transcript."""
        content = f"{question}|||{transcript}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _validate_results(self, results: Dict[str, Dict]) -> Dict[str, Dict]:
        """
        Validate agent results.
        
        Checks:
        - Scores in valid range (0-10)
        - Required fields present
        - Evidence exists for non-neutral scores
        """
        validated = {}
        
        for agent_name, result in results.items():
            try:
                # Validate score
                score = result.get('score')
                if score is None:
                    logger.warning(f"Agent {agent_name} missing score")
                    continue
                
                if not (0.0 <= score <= 10.0):
                    logger.warning(
                        f"Agent {agent_name} score out of range: {score}, clamping"
                    )
                    result['score'] = max(0.0, min(10.0, score))
                
                # Validate confidence
                confidence = result.get('confidence', 0.5)
                if not (0.0 <= confidence <= 1.0):
                    logger.warning(
                        f"Agent {agent_name} confidence out of range: {confidence}, clamping"
                    )
                    result['confidence'] = max(0.0, min(1.0, confidence))
                
                # Check for evidence on extreme scores
                if abs(score - 5.0) > 2.0:
                    evidence = result.get('evidence', [])
                    if not evidence:
                        logger.warning(
                            f"Agent {agent_name} has extreme score ({score}) but no evidence"
                        )
                
                # Validate required fields
                required_fields = ['score', 'confidence', 'justification']
                for field in required_fields:
                    if field not in result:
                        logger.warning(f"Agent {agent_name} missing field: {field}")
                        if field == 'justification':
                            result[field] = "No justification provided"
                
                validated[agent_name] = result
                
            except Exception as e:
                logger.error(f"Validation error for {agent_name}: {e}")
        
        return validated
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform comprehensive health check on all agents.
        
        Returns:
            Dict with health status for each agent and overall system
        """
        logger.info("Performing health check on all agents...")
        
        health = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'total_agents': len(self.agents),
            'healthy_agents': 0,
            'degraded_agents': 0,
            'failed_agents': 0,
            'agents': {},
            'cache': self.cache.stats() if self.cache else None,
        }
        
        for agent_name, agent in self.agents.items():
            try:
                # Get monitoring stats
                stats = self.health_monitor.get_stats(agent_name)
                is_healthy = self.health_monitor.is_healthy(agent_name)
                
                agent_health = {
                    'status': 'healthy' if is_healthy else 'degraded',
                    'success_rate': stats['success_rate'],
                    'calls': stats['calls'],
                    'avg_time_ms': stats['avg_time_ms'],
                }
                
                health['agents'][agent_name] = agent_health
                
                if is_healthy:
                    health['healthy_agents'] += 1
                elif stats['calls'] > 0:
                    health['degraded_agents'] += 1
                else:
                    # Never called - assume healthy
                    health['healthy_agents'] += 1
                    
            except Exception as e:
                logger.error(f"Health check failed for {agent_name}: {e}")
                health['agents'][agent_name] = {'status': 'failed', 'error': str(e)}
                health['failed_agents'] += 1
        
        # Overall status
        if health['failed_agents'] > 0:
            health['status'] = 'degraded'
        if health['failed_agents'] >= len(self.agents) // 2:
            health['status'] = 'critical'
        
        logger.info(
            f"Health check complete: {health['healthy_agents']} healthy, "
            f"{health['degraded_agents']} degraded, {health['failed_agents']} failed"
        )
        
        return health
    
    def get_performance_stats(self) -> Dict:
        """Get overall performance statistics."""
        stats = {
            'total_analyses': self.total_analyses,
            'total_time': self.total_time,
            'avg_time': self.total_time / self.total_analyses if self.total_analyses > 0 else 0,
            'agents': {}
        }
        
        for agent_name in self.agents.keys():
            stats['agents'][agent_name] = self.health_monitor.get_stats(agent_name)
        
        return stats
    
    def reset_stats(self):
        """Reset all statistics and monitoring data."""
        self.health_monitor = AgentHealthMonitor()
        self.total_analyses = 0
        self.total_time = 0.0
        if self.cache:
            self.cache.clear()
        logger.info("Statistics reset")
    
    def get_agent_names(self) -> List[str]:
        """Get list of all available agent names."""
        return list(self.agents.keys())
    
    def is_agent_available(self, agent_name: str) -> bool:
        """Check if agent is available."""
        return agent_name in self.agents
    
    async def analyze_single(
        self,
        agent_name: str,
        question: str,
        transcript: str
    ) -> Dict:
        """
        Analyze with a single specific agent.
        
        Args:
            agent_name: Name of agent to use
            question: Interview question
            transcript: Response transcript
            
        Returns:
            Agent result dict
            
        Raises:
            ValueError: If agent not available
        """
        if agent_name not in self.agents:
            raise ValueError(f"Agent not available: {agent_name}")
        
        return await self._execute_agent_with_retry(
            agent_name, question, transcript, max_retries=2
        )
    
    def __repr__(self) -> str:
        return f"AgentManager(agents={len(self.agents)}, caching={self.enable_caching})"
    
    def __len__(self) -> int:
        return len(self.agents)
