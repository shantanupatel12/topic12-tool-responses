"""Topic 12 tool-response processing implementation."""
import hashlib, json, time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from pathlib import Path

def envelope(ok, data=None, error=None, **meta):
    return {"ok": bool(ok), "data": data, "error": error, "meta": meta}

def count_tokens(text): return max(1, (len(text)+3)//4) if text else 0

def truncate_to_budget(text, budget):
    if budget < 1: raise ValueError("budget must be positive")
    if count_tokens(text) <= budget: return text, False
    limit=budget*4; suffix=" …[TRUNCATED]"
    return text[:max(0,limit-len(suffix))]+suffix[:limit], True

class RetryableToolError(Exception): pass
class FatalToolError(Exception): pass
class UserFixableToolError(Exception): pass

def classify_error(exc):
    if isinstance(exc,(TimeoutError,ConnectionError,RetryableToolError)): return "retryable"
    if isinstance(exc,UserFixableToolError): return "user_fixable"
    return "fatal"

def run_with_retry(fn, attempts=3, base_delay=.01, sleep=time.sleep, logs=None):
    for attempt in range(1,attempts+1):
        try: return fn()
        except Exception as exc:
            kind=classify_error(exc)
            if logs is not None: logs.append({"event":"tool_error","class":kind,"attempt":attempt,"message":str(exc)})
            if kind!="retryable" or attempt==attempts: raise
            delay=base_delay*2**(attempt-1)
            if logs is not None: logs.append({"event":"retry_wait","seconds":delay})
            sleep(delay)

def call_with_timeout(fn, seconds):
    pool=ThreadPoolExecutor(max_workers=1); future=pool.submit(fn)
    try: return future.result(timeout=seconds)
    except FutureTimeout as exc:
        future.cancel(); raise TimeoutError(f"tool timed out after {seconds}s") from exc
    finally: pool.shutdown(wait=False,cancel_futures=True)

class RunCache:
    def __init__(self): self.items={}
    def key(self,name,args): return hashlib.sha256((name+json.dumps(args,sort_keys=True)).encode()).hexdigest()
    def get(self,name,args): return self.items.get(self.key(name,args))
    def set(self,name,args,value): self.items[self.key(name,args)]=value

class StepLimiter:
    def __init__(self,limit): self.limit,self.steps=limit,0
    def check(self):
        if self.steps>=self.limit: raise RuntimeError(f"step limit reached ({self.limit})")
        self.steps+=1

def validate_output(value,required): return isinstance(value,dict) and all(k in value for k in required)

def quarantine(value,path,reason):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    with open(path,"a",encoding="utf-8") as f: f.write(json.dumps({"reason":reason,"rejected_output":value})+"\\n")

ORDERS=[{"order_id":101,"status":"shipped","customer":"Asha","tracking":"TRK101","debug":"x"*80},{"order_id":102,"status":"processing","customer":"Ravi","tracking":None,"debug":"y"*80},{"order_id":103,"status":"shipped","customer":"Mina","tracking":"TRK103","debug":"z"*80}]
def search_orders(status=None): return [dict(x) for x in ORDERS if status is None or x["status"]==status]

class ToolObserver:
    def __init__(self,budget=120,max_steps=20,timeout=2,sleep=lambda _:None):
        self.budget,self.timeout,self.sleep=budget,timeout,sleep
        self.limiter,self.cache,self.logs=StepLimiter(max_steps),RunCache(),[]
    def observe(self,name,args,fn):
        try: self.limiter.check()
        except Exception as exc:
            self.logs.append({"event":"step_limit","message":str(exc)})
            return envelope(False,error=str(exc),error_class="fatal")
        cached=self.cache.get(name,args)
        if cached is not None:
            self.logs.append({"event":"cache_hit","tool":name})
            result=dict(cached); result["meta"]={**cached["meta"],"cached":True}; return result
        self.logs.append({"event":"cache_miss","tool":name})
        try:
            raw=run_with_retry(lambda:call_with_timeout(lambda:fn(**args),self.timeout),sleep=self.sleep,logs=self.logs)
            raw_text=json.dumps(raw,ensure_ascii=False); shaped,cut=truncate_to_budget(raw_text,self.budget)
            result=envelope(True,shaped,None,source=name,tokens=count_tokens(shaped),original_tokens=count_tokens(raw_text),truncated=cut,cached=False)
            self.cache.set(name,args,result); self.logs.append({"event":"tool_success","tool":name,"truncated":cut}); return result
        except Exception as exc:
            kind=classify_error(exc); self.logs.append({"event":"tool_failed","tool":name,"error_class":kind})
            return envelope(False,error={"type":type(exc).__name__,"message":str(exc)},source=name,error_class=kind,cached=False)

def run_ablation():
    rows=[]
    for i in range(1,11):
        status="shipped" if i%2 else "processing"; data=search_orders(status)
        raw=json.dumps(data); shaped=json.dumps([{"order_id":o["order_id"],"status":o["status"]} for o in data])
        rows.append({"goal_id":i,"expected_status":status,"raw_success":status in raw,"shaped_success":status in shaped,"raw_tokens":count_tokens(raw),"shaped_tokens":count_tokens(shaped)})
    return {"goals_tested":10,"raw_successes":sum(r["raw_success"] for r in rows),"shaped_successes":sum(r["shaped_success"] for r in rows),"rows":rows,"note":"Deterministic visibility benchmark, not an LLM-quality claim."}

def main():
    observer=ToolObserver()
    print(json.dumps(observer.observe("search_orders",{"status":"shipped"},search_orders),indent=2))
    print(json.dumps(observer.observe("search_orders",{"status":"shipped"},search_orders),indent=2))
    result=run_ablation(); Path("outputs").mkdir(exist_ok=True); Path("outputs/ablation_results.json").write_text(json.dumps(result,indent=2))
    Path("traces").mkdir(exist_ok=True); Path("traces/run_trace.json").write_text(json.dumps(observer.logs,indent=2))
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
