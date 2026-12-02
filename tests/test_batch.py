import asyncio
from backend import main

def test_partial_failure(monkeypatch):
    async def fake(text):
        if text=='bad': raise RuntimeError('provider error')
        return 'positive'
    monkeypatch.setattr(main,'classify',fake)
    job={'rows':[{'text':t,'status':'pending','label':None} for t in ['good','bad','']], 'processed':0}
    asyncio.run(main.process(job))
    assert job['processed']==3
    assert [r['status'] for r in job['rows']]==['complete','error','error']

def test_concurrency(monkeypatch):
    active=peak=0
    async def fake(text):
        nonlocal active,peak
        active+=1; peak=max(peak,active)
        await asyncio.sleep(.01)
        active-=1
        return 'neutral'
    monkeypatch.setattr(main,'classify',fake)
    job={'rows':[{'text':str(i),'status':'pending'} for i in range(8)],'processed':0}
    asyncio.run(main.process(job))
    assert peak>1

def test_enum():
    import pytest
    from pydantic import ValidationError
    with pytest.raises(ValidationError): main.Classification(label='happy')
