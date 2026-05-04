"""
Agent 5: Life Events & News Sentiment Agent
Detects asset-level news events and analyzes sentiment using web search
"""
import os
from datetime import datetime, timedelta
import logging
import pandas as pd

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition, WebSearchPreviewTool
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file
logger = logging.getLogger(__name__)



class LifeEventsAgent:
    """Detects asset-level life events via web search and sentiment analysis."""

    DEFAULT_SOURCES = [
        "Financial Times",
        "Bloomberg",
        "Economic Times",
        "Financial Express",
        "Reuters"
    ]

    def __init__(self, azure_endpoint=None, model=None, lookback_days=30, sources=None, agent_name=None):
        self.azure_endpoint = azure_endpoint or os.getenv("FOUNDRY_PROJECT_ENDPOINT")
        self.model = model or os.getenv("MODEL_DEPLOYMENT_NAME")
        self.lookback_days = lookback_days
        self.sources = sources or self.DEFAULT_SOURCES
        self.agent_name = agent_name or "life-events-web-search-agent"
        self.enabled = False
        self.openai_client = None
        self.project_client = None
        self.search_tool = None
        self._setup_search_agent()
        print("Foundry endpoint:", self.azure_endpoint)


    def _setup_search_agent(self):
        """Set up Azure AI Projects web search agent if environment is configured."""
        try:
            if not self.azure_endpoint or not self.model:
                raise ValueError("Missing Foundry endpoint or model deployment settings.")

            # Strip quotes from environment variables
            endpoint = self.azure_endpoint.strip('"').strip("'")
            
            # Initialize with explicit parameters
            self.project_client = AIProjectClient(
                endpoint=endpoint,
                credential=DefaultAzureCredential(exclude_environment_credential=True)
            )
            self.openai_client = self.project_client.get_openai_client()
            self.search_tool = WebSearchPreviewTool()
            self._ensure_agent()
            self.enabled = True
            logger.info("✓ LifeEventsAgent enabled with WebSearch tool")
            
        except Exception as exc:
            logger.warning(f"⚠️ LifeEventsAgent disabled: {type(exc).__name__}: {exc}")
            self.enabled = False

    def _ensure_agent(self):
        """Create or update a web-search grounding agent in Foundry."""
        try:
            self.project_client.agents.create_version(
                agent_name=self.agent_name,
                definition=PromptAgentDefinition(
                    model=self.model,
                    instructions=(
                        "You are a financial news analyst. Use the web search tool to find recent news "
                        "about securities, companies, sectors, and client holdings. "
                        "Summarize the 3 most relevant developments and their impact (positive/negative/neutral)."
                    ),
                    tools=[self.search_tool]
                )
            )
            logger.debug("✓ LifeEventsAgent version created/updated in Foundry")
        except Exception:
            # Ignore if agent version already exists
            pass

    def _build_search_query(self, asset_name, start_date, end_date):
        """Build search query for asset"""
        sources = ", ".join(self.sources)
        return (
            f"Search financial news for {asset_name} between {start_date:%Y-%m-%d} and {end_date:%Y-%m-%d}. "
            f"Focus on reputable outlets such as {sources}. "
            "Return the 3 most relevant developments, headlines, and whether the news is positive, negative, or neutral for the asset."
        )

    def _analyze_sentiment(self, text):
        """Analyze sentiment of news text"""
        if not text or not isinstance(text, str):
            return 0.0
        
        positive_terms = {
            "gain", "up", "surge", "beat", "strong", "optimistic", "upgrade", "bullish", "growth", "record",
            "outperform", "expansion", "positive", "acquire", "partnership", "investment", "rally", "exceeds",
            "profit", "revenue", "increase", "success", "approval", "contract", "deal"
        }
        negative_terms = {
            "drop", "down", "weak", "miss", "fear", "decline", "sell", "loss", "bearish", "warning", "risk",
            "slowdown", "regulation", "lawsuit", "fine", "recession", "downgrade", "crash", "tumble",
            "deficit", "loss", "fail", "reject", "cancel", "default", "breach"
        }

        text_lower = text.lower()
        pos_count = sum(text_lower.count(term) for term in positive_terms)
        neg_count = sum(text_lower.count(term) for term in negative_terms)
        total = max(pos_count + neg_count, 1)
        score = (pos_count - neg_count) / total
        return round(score, 3)

    def _normalize_sentiment(self, score):
        """Convert sentiment score to label"""
        if score >= 0.2:
            return "POSITIVE"
        if score <= -0.2:
            return "NEGATIVE"
        return "NEUTRAL"

    def search_news_for_asset(self, asset_name, timeframe_days=None):
        """Search news for an asset and return a text summary."""
        timeframe_days = timeframe_days or self.lookback_days
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=timeframe_days)

        if not self.enabled:
            logger.warning(f"Web search not available for {asset_name}")
            return f"Web search not configured. Unable to fetch news for {asset_name}."

        query = self._build_search_query(asset_name, start_date, end_date)
        
        try:
            # Create conversation for this asset search
            conversation = self.openai_client.conversations.create()
            
            # Submit search task to agent
            response = self.openai_client.responses.create(
                conversation=conversation.id,
                extra_body={
                    "agent_reference": {
                        "name": "quantica-market-news-agent",
                        "version": "2",
                        "type": "agent_reference"
                    }
                },
                input=query
            )
            
            result = getattr(response, "output_text", str(response)).strip()
            logger.info(f"✓ News search completed for {asset_name}")
            return result
            
        except Exception as exc:
            logger.error(f"News search failed for {asset_name}: {exc}")
            return f"News search failed for {asset_name}: {exc}"

    def analyze_portfolio_news(self, portfolio_df, timeframe_days=None):
        """Analyze asset-level sentiment for the portfolio over the requested window."""
        timeframe_days = timeframe_days or self.lookback_days
        
        # Get unique assets
        assets = (
            portfolio_df[['Asset_Name', 'Ticker', 'Asset_Type']]
                .drop_duplicates()
                .fillna('Unknown')
                .head(10)  # Top 10 assets by unique count
        )

        results = []
        
        logger.info(f"Analyzing news for {len(assets)} assets over {timeframe_days} days...")
        
        for idx, row in assets.iterrows():
            asset_name = row['Asset_Name'] if row['Asset_Name'] else row['Ticker']
            ticker = row['Ticker'] if row['Ticker'] else asset_name
            asset_type = row['Asset_Type']
            
            # Search news (SEQUENTIAL - waits for response)
            news_text = self.search_news_for_asset(asset_name, timeframe_days=timeframe_days)
            
            # Analyze sentiment (sequential)
            sentiment_score = self._analyze_sentiment(news_text)
            sentiment_label = self._normalize_sentiment(sentiment_score)

            results.append({
                'asset_name': asset_name,
                'ticker': ticker,
                'asset_type': asset_type,
                'news_summary': news_text[:500],  # Limit summary length
                'sentiment_score': sentiment_score,
                'sentiment': sentiment_label,
                'timeframe_days': timeframe_days,
                'timestamp': datetime.utcnow().isoformat()
            })
            
            logger.info(f"  {asset_name}: {sentiment_label} (score: {sentiment_score})")

        return results

    def summarize_sentiment_signals(self, signals):
        """Summarize negative or watchlist signals across the portfolio."""
        if not signals:
            return "No life-event signals available."

        negative_assets = [s for s in signals if s['sentiment'] == 'NEGATIVE']
        neutral_assets = [s for s in signals if s['sentiment'] == 'NEUTRAL']
        positive_assets = [s for s in signals if s['sentiment'] == 'POSITIVE']

        summary = [
            f"Analyzed {len(signals)} assets over the last {signals[0]['timeframe_days']} days.",
            f"Positive signals: {len(positive_assets)}",
            f"Neutral signals: {len(neutral_assets)}",
            f"Negative signals: {len(negative_assets)}"
        ]
        
        if positive_assets:
            summary.append("Strong performers: " + ", ".join({s['asset_name'] for s in positive_assets}))
        
        if negative_assets:
            summary.append("⚠️ Watchlist assets: " + ", ".join({s['asset_name'] for s in negative_assets}))

        return " \n".join(summary)

    def generate_investment_insights(self, sentiment_results):
        """Generate actionable investment insights from sentiment analysis"""
        if not sentiment_results:
            return "No insights available."
        
        negative_count = len([s for s in sentiment_results if s['sentiment'] == 'NEGATIVE'])
        positive_count = len([s for s in sentiment_results if s['sentiment'] == 'POSITIVE'])
        
        insights = []
        
        if negative_count > positive_count:
            insights.append("⚠️ Market sentiment is predominantly negative - consider defensive positioning")
        elif positive_count > negative_count:
            insights.append("✓ Market sentiment is positive - growth assets may present opportunities")
        else:
            insights.append("↔️ Market sentiment is mixed - maintain balanced exposure")
        
        # Find strongest positive and negative
        strongest_positive = max([s for s in sentiment_results if s['sentiment'] == 'POSITIVE'], 
                                 key=lambda x: x['sentiment_score'], default=None)
        strongest_negative = min([s for s in sentiment_results if s['sentiment'] == 'NEGATIVE'], 
                                key=lambda x: x['sentiment_score'], default=None)
        
        if strongest_positive:
            insights.append(f"✓ {strongest_positive['asset_name']} shows strong positive momentum")
        
        if strongest_negative:
            insights.append(f"⚠️ {strongest_negative['asset_name']} faces headwinds - monitor closely")
        
        return " \n".join(insights)
    
    def create_sample_portfolio(self):
        """Create synthetic portfolio data for testing."""
        import numpy as np
        
        clients = ['Client_A', 'Client_B', 'Client_C']
        assets = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'META', 'SPY', 'BND']
        
        data = []
        for client in clients:
            for asset in assets:
                data.append({
                    'Client_Name': client,
                    'Asset_Name': asset,
                    'Ticker': asset,
                    'Asset_Type': 'Stock' if asset in ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'META'] else 'ETF',
                    'Quantity': np.random.randint(10, 100),
                    'Current_Price': round(np.random.uniform(100, 1500), 2),
                    'Market_Value': lambda row: round(row['Quantity'] * row['Current_Price'], 2)
                })
        
        return pd.DataFrame(data)

if __name__ == "__main__":
    # Simple test run
    agent = LifeEventsAgent()
    
    if not agent.enabled:
        print("LifeEventsAgent is not enabled. Check configuration and logs.")
        exit(1)
    
    # Create sample portfolio data
    portfolio_df = agent.create_sample_portfolio()
    
    # Analyze news sentiment for the portfolio
    results = agent.analyze_portfolio_news(portfolio_df)
    
    # Summarize signals
    summary = agent.summarize_sentiment_signals(results)
    print("\n" + "=" * 70)
    print("📈 LIFE EVENTS & NEWS SENTIMENT SUMMARY")
    print("=" * 70)
    print(summary)
    
    # Generate insights
    insights = agent.generate_investment_insights(results)
    print("\n" + "=" * 70)
    print("💡 INVESTMENT INSIGHTS")
    print("=" * 70)
    print(insights)
