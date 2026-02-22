from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from api.database import get_db_session, get_neo4j_driver
from models.schemas import GraphQueryRequest, GraphExploreRequest
from services.graph_service import GraphService

router = APIRouter()

@router.post("/query")
async def execute_graph_query(
    request: GraphQueryRequest,
    db: AsyncSession = Depends(get_db_session)
):
    service = GraphService(get_neo4j_driver())
    
    try:
        results = await service.execute_query(request.cypher, request.parameters)
        return {"results": results, "count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Query error: {str(e)}")

@router.post("/explore")
async def explore_graph(
    request: GraphExploreRequest,
    db: AsyncSession = Depends(get_db_session)
):
    service = GraphService(get_neo4j_driver())
    
    graph_data = await service.explore_neighborhood(
        node_id=request.node_id,
        node_type=request.node_type,
        depth=request.depth,
        relationship_types=request.relationship_types
    )
    
    return graph_data
