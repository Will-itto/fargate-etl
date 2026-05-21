#!/bin/bash
set -e

echo "🚀 Iniciando ETL Processor en Fargate..."
echo "S3_BUCKET: ${S3_BUCKET:-not set}"
echo "REDSHIFT_HOST: ${REDSHIFT_HOST:-not set}"

# Ejecutar el procesador ETL
python -c "from etl_processor import lambda_handler; import sys, json; event = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}; lambda_handler(event, None)" "$@"

echo "✅ ETL Processor completado"