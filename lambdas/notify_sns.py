import boto3
import json
import os

sns = boto3.client('sns')

def lambda_handler(event, context):
    """
    Envía notificación SNS del resultado
    """
    print(f"Evento: {json.dumps(event)}")
    
    topic_arn = os.environ.get('SNS_TOPIC_ARN')
    
    message = f"""
    ✅ ETL Process Completed
    
    Status: {event.get('status')}
    Bucket: {event.get('bucket')}
    File: {event.get('key')}
    Records: {event.get('records_processed', 0)}
    Task ARN: {event.get('taskArn', 'N/A')}
    """
    
    response = sns.publish(
        TopicArn=topic_arn,
        Subject='ETL with Fargate - Notification',
        Message=message
    )
    
    return {
        'statusCode': 200,
        'messageId': response['MessageId']
    }