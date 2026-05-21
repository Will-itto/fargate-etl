import boto3
import json
import os

ecs = boto3.client('ecs')
s3 = boto3.client('s3')

def lambda_handler(event, context):
    """
    Lambda que inicia una tarea ECS/Fargate para procesar ETL
    """
    print(f"Evento recibido: {json.dumps(event)}")
    
    try:
        # Obtener información del archivo
        if 'Records' in event:
            bucket = event['Records'][0]['s3']['bucket']['name']
            key = event['Records'][0]['s3']['object']['key']
        else:
            bucket = event.get('bucket')
            key = event.get('key')
        
        # Configuración de Fargate desde variables de entorno
        cluster = os.environ.get('ECS_CLUSTER', 'etl-cluster')
        task_definition = os.environ.get('TASK_DEFINITION', 'etl-task:latest')
        subnet_ids = os.environ.get('SUBNET_IDS', '').split(',')
        security_group_ids = os.environ.get('SECURITY_GROUP_IDS', '').split(',')
        
        # Preparar comando para la tarea
        command = [
            'python', '-c',
            f'from etl_processor import lambda_handler; lambda_handler({json.dumps({"bucket": bucket, "key": key})})'
        ]
        
        # Iniciar tarea Fargate
        response = ecs.run_task(
            cluster=cluster,
            taskDefinition=task_definition,
            launchType='FARGATE',
            networkConfiguration={
                'awsvpcConfiguration': {
                    'subnets': subnet_ids,
                    'securityGroups': security_group_ids,
                    'assignPublicIp': 'ENABLED'
                }
            },
            overrides={
                'containerOverrides': [{
                    'name': 'etl-processor',
                    'command': command,
                    'environment': [
                        {'name': 'S3_BUCKET', 'value': bucket},
                        {'name': 'REDSHIFT_HOST', 'value': os.environ.get('REDSHIFT_HOST')},
                        {'name': 'REDSHIFT_PORT', 'value': os.environ.get('REDSHIFT_PORT', '5439')},
                        {'name': 'REDSHIFT_DB', 'value': os.environ.get('REDSHIFT_DB')},
                        {'name': 'REDSHIFT_USER', 'value': os.environ.get('REDSHIFT_USER')},
                        {'name': 'REDSHIFT_PASSWORD', 'value': os.environ.get('REDSHIFT_PASSWORD')}
                    ]
                }]
            }
        )
        
        tasks = response.get('tasks', [])
        if tasks:
            task_arn = tasks[0]['taskArn']
            print(f"✅ Tarea Fargate iniciada: {task_arn}")
            return {
                'statusCode': 200,
                'status': 'SUCCESS',
                'taskArn': task_arn,
                'bucket': bucket,
                'key': key
            }
        else:
            failures = response.get('failures', [])
            raise Exception(f"Error iniciando tarea: {failures}")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return {
            'statusCode': 500,
            'status': 'ERROR',
            'error': str(e)
        }