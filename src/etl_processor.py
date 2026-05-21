#!/usr/bin/env python3
"""
ETL Processor para ejecutar en Docker/Fargate
Procesa archivos Excel desde S3 y carga en Redshift
"""
import boto3
import pandas as pd
import json
import os
import sys
import logging
from datetime import datetime
from redshift_loader import RedshiftLoader

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuración desde variables de entorno
S3_BUCKET = os.environ.get('S3_BUCKET', 'etl-bucket')
REDSHIFT_HOST = os.environ.get('REDSHIFT_HOST', 'localhost')
REDSHIFT_PORT = os.environ.get('REDSHIFT_PORT', '5439')
REDSHIFT_DB = os.environ.get('REDSHIFT_DB', 'etldb')
REDSHIFT_USER = os.environ.get('REDSHIFT_USER', 'admin')
REDSHIFT_PASSWORD = os.environ.get('REDSHIFT_PASSWORD', 'password')

def lambda_handler(event, context):
    """
    Handler principal para procesar ETL
    """
    logger.info(f"Iniciando procesamiento ETL con evento: {json.dumps(event)}")
    
    try:
        # Extraer información del evento
        if 'Records' in event:  # Evento de S3
            bucket = event['Records'][0]['s3']['bucket']['name']
            key = event['Records'][0]['s3']['object']['key']
        else:  # Evento directo de Step Functions
            bucket = event.get('bucket')
            key = event.get('key')
        
        if not bucket or not key:
            raise ValueError("No se encontró bucket o key en el evento")
        
        # Procesar archivo Excel
        result = process_excel_file(bucket, key)
        
        # Cargar a Redshift
        load_to_redshift(result)
        
        logger.info("✅ ETL completado exitosamente")
        
        return {
            'statusCode': 200,
            'status': 'SUCCESS',
            'records_processed': len(result),
            'bucket': bucket,
            'key': key,
            'processed_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Error en ETL: {str(e)}")
        return {
            'statusCode': 500,
            'status': 'ERROR',
            'error': str(e)
        }

def process_excel_file(bucket, key):
    """
    Procesa archivo Excel desde S3
    """
    s3 = boto3.client('s3')
    
    # Descargar archivo
    download_path = f"/tmp/{os.path.basename(key)}"
    logger.info(f"Descargando s3://{bucket}/{key} -> {download_path}")
    s3.download_file(bucket, key, download_path)
    
    # Leer Excel
    df = pd.read_excel(download_path)
    logger.info(f"📊 Excel leído: {len(df)} filas, {len(df.columns)} columnas")
    
    # Tomar solo 1 registro para la prueba
    if len(df) > 1:
        logger.info(f"Limitando a 1 registro (prueba)")
        df = df.head(1)
    
    # Transformaciones básicas
    df = df.fillna(0)
    
    # Agregar metadata
    df['fecha_proceso'] = datetime.now()
    df['fuente'] = f"s3://{bucket}/{key}"
    
    # Convertir a diccionario para JSON
    result = df.to_dict(orient='records')
    
    # Guardar resultado procesado en S3
    output_key = f"processed/{os.path.splitext(os.path.basename(key))[0]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    output_path = f"/tmp/{os.path.basename(output_key)}"
    
    with open(output_path, 'w') as f:
        json.dump(result, f, default=str)
    
    s3.upload_file(output_path, bucket, output_key)
    logger.info(f"📁 Resultado guardado en s3://{bucket}/{output_key}")
    
    return result

def load_to_redshift(records):
    """
    Carga registros a Redshift
    """
    if not records:
        logger.warning("No hay registros para cargar")
        return
    
    try:
        loader = RedshiftLoader(
            host=REDSHIFT_HOST,
            port=REDSHIFT_PORT,
            database=REDSHIFT_DB,
            user=REDSHIFT_USER,
            password=REDSHIFT_PASSWORD
        )
        
        # Conectar y crear tabla si no existe
        loader.connect()
        loader.create_table_if_not_exists()
        
        # Insertar registros
        for record in records:
            loader.insert_record(record)
        
        loader.close()
        logger.info(f"✅ {len(records)} registros cargados en Redshift")
        
    except Exception as e:
        logger.error(f"Error cargando a Redshift: {str(e)}")
        raise

if __name__ == "__main__":
    # Para ejecución local
    test_event = {
        'bucket': 'test-bucket',
        'key': 'sample.xlsx'
    }
    lambda_handler(test_event, None)