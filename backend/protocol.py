"""Adapter for a deliberately limited NLWeb v0.55 request/response subset."""
from .models import AskRequest, Message, NLAskRequest
from .agent import ask

async def ask_structured(req:NLAskRequest, origin=""):
    mode="list" if req.prefer.mode=="list" else "summarize"
    data=await ask(AskRequest(query=req.query.text,mode=mode,
                              history=[Message(role="user",content=x[:2400]) for x in req.context.prev]),origin)
    items=[]
    if mode=="summarize":
        items.append({"@type":"SearchSummary","text":data["answer"]})
    for hit in data["results"]:
        item=dict(hit["schema_object"])
        item["grounding"]={"url":hit["source"] or hit["url"]}
        items.append(item)
    return {"_meta":{"response_type":"answer","response_format":"conversational_search","version":"0.55",
                     "engine":data["engine"],"warning":data["warning"],"demo":True},"results":items}
