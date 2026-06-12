from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.agents.workflow import run_pipeline
from app.schemas.state import BugFixRequest, PipelineState

router = APIRouter(prefix="/api", tags=["patchmind"])


@router.post("/run")
async def run_bugfix(req: BugFixRequest) -> PipelineState:
    state = PipelineState(request=req)
    return run_pipeline(state)


@router.websocket("/stream")
async def stream_bugfix(ws: WebSocket) -> None:
    await ws.accept()
    try:
        payload = await ws.receive_json()
        req = BugFixRequest(**payload)
        raw_state = run_pipeline(PipelineState(request=req))
        state = PipelineState(**raw_state) if isinstance(raw_state, dict) else raw_state

        for entry in state.history:
            await ws.send_json(
                {
                    "type": "agent_event",
                    "role": entry.role,
                    "summary": entry.summary,
                    "output": entry.output,
                    "score": entry.score,
                }
            )

        await ws.send_json(
            {
                "type": "done",
                "accepted": state.accepted,
                "final_code": state.final_code,
                "reasoning": state.explanation,
                "reflection": state.reflection,
                "provider": state.provider,
                "model_used": state.model_used,
                "gate_results": [item.model_dump() for item in state.gate_results],
            }
        )
    except WebSocketDisconnect:
        return
