"""
Schema Summarization Utilities

Reduces large schemas from ~85K tokens to ~10-12K tokens while preserving
critical information for the LLM to generate correct queries.

IMPORTANT: This should eventually move to MCP server as a format parameter:
    describe_data(format="summary")

For now, this is a workaround on the agent side.
"""

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def summarize_schema(full_schema: Dict[str, Any]) -> str:
    """
    Create concise summary of data schema.
    
    Preserves:
    - All cube/table names
    - First 5 measures/fields per cube (with TYPES!)
    - First 5 dimensions/columns per cube (with TYPES!)
    - Type information (critical for correct query generation)
    
    Args:
        full_schema: Complete schema from describe_data tool
    
    Returns:
        Markdown formatted summary string
    """
    try:
        # Handle both cube and generic schema formats
        cubes = full_schema.get("cubes", [])
        tables = full_schema.get("tables", [])
        entities = cubes or tables
        
        if not entities:
            return "# Data Schema\n\n*Schema available via tools*"
        
        parts = ["# Data Schema Summary\n"]
        parts.append(f"**Total Entities**: {len(entities)}\n")
        
        # Summarize first 50 entities
        for entity in entities[:50]:
            entity_name = entity.get("name", "")
            entity_type = entity.get("type", "table")
            title = entity.get("title", "")
            description = entity.get("description", "")
            
            parts.append(f"\n## {entity_name}")
            if title and title != entity_name:
                parts.append(f" - {title}")
            parts.append(f" ({entity_type})")
            
            if description:
                short_desc = description[:200] + "..." if len(description) > 200 else description
                parts.append(f"\n{short_desc}")
            
            # Measures/Metrics with TYPES (CRITICAL!)
            measures = entity.get("measures", [])
            if measures:
                parts.append(f"\n**Measures** ({len(measures)}): ")
                key_measures = []
                for m in measures[:5]:
                    name = m.get("name", "")
                    mtype = m.get("type", "unknown")
                    key_measures.append(f"{name} ({mtype})")
                parts.append(", ".join(key_measures))
                if len(measures) > 5:
                    parts.append(f" ... +{len(measures)-5} more")
            
            # Dimensions/Columns with TYPES (CRITICAL!)
            dimensions = entity.get("dimensions", [])
            if dimensions:
                parts.append(f"\n**Dimensions** ({len(dimensions)}): ")
                key_dims = []
                for d in dimensions[:5]:
                    name = d.get("name", "")
                    dtype = d.get("type", "unknown")
                    key_dims.append(f"{name} ({dtype})")
                parts.append(", ".join(key_dims))
                if len(dimensions) > 5:
                    parts.append(f" ... +{len(dimensions)-5} more")
            
            parts.append("\n")
        
        if len(entities) > 50:
            parts.append(f"\n... and {len(entities) - 50} more entities\n")
        
        # Add type guidance
        parts.append("\n---\n")
        parts.append("**IMPORTANT - Field Types**:\n")
        parts.append("- `(time)` fields: Use for time-based grouping with granularity\n")
        parts.append("- `(string)` fields: Use for grouping and filtering (NOT for timestamps!)\n")
        parts.append("- `(number)` fields: Use for metrics or numeric grouping\n")
        parts.append("- Always respect the type when building queries\n")
        
        return "".join(parts)
    
    except Exception as e:
        logger.error(f"Schema summarization failed: {e}")
        return "# Schema Summary\n\n*Schema details available from tools*"


def estimate_tokens(text: str) -> int:
    """
    Rough estimate of token count.
    
    OpenAI tokenization is ~4 chars per token on average.
    """
    return len(text) // 4


