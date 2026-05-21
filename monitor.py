import boto3
import time

ecs = boto3.client('ecs')
logs = boto3.client('logs')

def monitor_task(task_arn, cluster='etl-cluster'):
    """Monitorea una tarea ECS"""
    print(f"Monitoreando tarea: {task_arn}")
    
    while True:
        response = ecs.describe_tasks(
            cluster=cluster,
            tasks=[task_arn]
        )
        
        task = response['tasks'][0]
        status = task['lastStatus']
        
        print(f"Estado: {status}")
        
        if status == 'STOPPED':
            exit_code = task['containers'][0]['exitCode']
            if exit_code == 0:
                print("✅ Tarea completada exitosamente")
            else:
                print(f"❌ Tarea falló con código {exit_code}")
            
            # Mostrar logs
            log_group = f"/ecs/{task['taskDefinitionArn'].split('/')[-1]}"
            log_stream = task['containers'][0]['logStreamName']
            
            logs_response = logs.get_log_events(
                logGroupName=log_group,
                logStreamName=log_stream,
                startFromHead=True
            )
            
            for event in logs_response['events']:
                print(f"[LOG] {event['message']}")
            
            break
        
        time.sleep(5)

# Uso
task_arn = "arn:aws:ecs:us-east-1:123456789012:task/etl-cluster/abc123"
monitor_task(task_arn)