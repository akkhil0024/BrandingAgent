import asyncio,os
from temporalio.client import Client,Schedule,ScheduleActionStartWorkflow,ScheduleSpec,SchedulePolicy,ScheduleOverlapPolicy
from temporalio.worker import Worker
from concurrent.futures import ThreadPoolExecutor
from branding.durable import BrandWorkflow,generate_draft
SCHEDULES={"research":"0 6 * * *","linkedin":"0 7 * * *","networking":"0 10 * * *","github-medium":"30 12 * * 2,5","conference":"0 17 * * *","analytics":"0 20 * * *"}
async def main():
    import sys
    client=await Client.connect(os.environ["TEMPORAL_ADDRESS"],namespace=os.getenv("TEMPORAL_NAMESPACE","default"))
    if sys.argv[1:]==["install"]:
        for task,cron in SCHEDULES.items():
            await client.create_schedule("brand-"+task,Schedule(action=ScheduleActionStartWorkflow(BrandWorkflow.run,task,id="brand-"+task,task_queue="branding"),spec=ScheduleSpec(cron_expressions=[cron],time_zone_name="Asia/Kolkata"),policy=SchedulePolicy(overlap=ScheduleOverlapPolicy.SKIP)))
    elif sys.argv[1:]==["worker"]:
        with ThreadPoolExecutor(max_workers=3) as pool:
            await Worker(client,task_queue="branding",workflows=[BrandWorkflow],activities=[generate_draft],activity_executor=pool,max_concurrent_activities=3).run()
    else: raise SystemExit("use install or worker")
if __name__=="__main__": asyncio.run(main())
