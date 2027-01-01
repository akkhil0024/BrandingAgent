"""Emit administrator-reviewed registry and policy manifests, never auto-approve."""
import os,json
from branding.agents import definitions
def manifest(tenant,models):
    agents=definitions(models)
    agents.append(dict(agent_id="brand-supervisor",version="1.0.0",name="Personal Brand Supervisor",description="Deterministic bounded delegation",capabilities=["route"],allowed_tools=[],system_prompt="No external actions.",model_name=models["economy"]))
    policies=[dict(policy_id=a["agent_id"]+"-"+tenant,tenant_id=tenant,agent_id=a["agent_id"],agent_version="1.0.0",allowed_tools=[],allowed_models=[a["model_name"]],approval_required_tools=[],limits=dict(max_agent_steps=2,max_tool_calls=0,max_context_tokens=8192,max_output_tokens=3000),enabled=True) for a in agents]
    return {"agents":agents,"policies":policies}
if __name__=="__main__":
    print(json.dumps(manifest(os.environ["BRAND_TENANT"],{t:os.environ[t.upper()+"_DEPLOYMENT_ID"] for t in ("economy","balanced","premium")}),indent=2))
