import asyncio
import redis
import yaml
import structlog
from pathlib import Path

from data_pipeline.raw_feeds.development_feed import DevelopmentFeed
from data_pipeline.processed.quote_processor import QuoteProcessor

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

async def main():
    """Run data pipeline"""
    
    # Load config
    with open('../config/database.yaml', 'r') as f:
        db_config = yaml.safe_load(f)
        
    # Initialize Redis
    redis_client = redis.Redis(**db_config['redis'])
    
    # Initialize components
    feed = DevelopmentFeed({})
    processor = QuoteProcessor(redis_client)
    
    # Connect and subscribe
    await feed.connect()
    await feed.subscribe_options(['SPY', 'QQQ', 'IWM'])  # Start with ETFs
    
    # Start heartbeat monitor
    asyncio.create_task(feed.heartbeat_monitor())
    
    # Process quotes
    logger.info("Starting quote processing")
    
    try:
        async for quote in feed.stream_quotes():
            processed = await processor.process_quote(quote)
            
            if processed:
                logger.info("Quote processed", 
                          symbol=processed.symbol,
                          strike=float(processed.strike),
                          type=processed.option_type,
                          mid=float(processed.mid_price))
                          
            # Print stats every 100 quotes
            if processor.processed_count % 100 == 0:
                stats = processor.get_stats()
                logger.info("Pipeline stats", **stats)
                
    except KeyboardInterrupt:
        logger.info("Shutting down")
        await feed.disconnect()
        
if __name__ == "__main__":
    asyncio.run(main())
