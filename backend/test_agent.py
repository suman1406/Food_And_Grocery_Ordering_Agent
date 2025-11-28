import logging
import sys
from dotenv import load_dotenv

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

load_dotenv(".env.local")

logger.info("Testing agent import...")
try:
    from src.agent import entrypoint, prewarm
    logger.info("✅ Agent import successful")
except Exception as e:
    logger.error(f"❌ Agent import failed: {e}")
    sys.exit(1)

logger.info("Testing LiveKit imports...")
try:
    from livekit.agents import WorkerOptions, cli
    logger.info("✅ LiveKit imports successful")
except Exception as e:
    logger.error(f"❌ LiveKit imports failed: {e}")
    sys.exit(1)

logger.info("Testing data file loading...")
try:
    from src.agent import CATALOG, RECIPES
    logger.info(f"✅ Catalog: {len(CATALOG.get('items', []))} items")
    logger.info(f"✅ Recipes: {len(RECIPES.get('recipes', []))} recipes")
except Exception as e:
    logger.error(f"❌ Data loading failed: {e}")
    sys.exit(1)

logger.info("=" * 50)
logger.info("All tests passed! Agent is ready.")
logger.info("=" * 50)
