#!/bin/bash

echo "🧪 Probando ETL localmente con Docker Compose..."

# Iniciar servicios
docker-compose up -d localstack postgres

echo "Esperando que los servicios estén listos..."
sleep 10

# Crear bucket en LocalStack
aws --endpoint-url=http://localhost:4566 s3 mb s3://local-bucket

# Crear archivo Excel de prueba
python3 -c "
import pandas as pd
df = pd.DataFrame({
    'id': [1],
    'nombre': ['Test Local'],
    'edad': [25],
    'email': ['local@test.com']
})
df.to_excel('test.xlsx', index=False)
"

# Subir archivo
aws --endpoint-url=http://localhost:4566 s3 cp test.xlsx s3://local-bucket/input/

# Ejecutar ETL processor localmente
docker-compose run --rm etl-processor

echo "✅ Prueba local completada"