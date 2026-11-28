import asyncio
import pytest
import ai_engine as a

def test_reject_extra():
    with pytest.raises(ValueError):
        a.ReviewRequest(case_id="caries_demo", patient_name="test")

def test_graph(monkeypatch):
    class Fake:
        async def review(self,prompt): return "Unverified mock output"
    monkeypatch.setattr(a,"provider",lambda:Fake())
    result=asyncio.run(a.run_case("urgent_demo"))
    assert result["status"]=="unverified"
    assert "emergency" in result["warnings"][-1]
    assert result["qa"] and result["reasoning"]
