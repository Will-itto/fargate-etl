#!/bin/bash

set -e

# Configuración
AWS_REGION="us-east-1"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_REPO_NAME="etl-processor"
ECS_CLUSTER_NAME="etl-cluster"
STACK_NAME="etl-fargate-workflow"

echo "🐳 Desplegando ETL con Fargate..."

# 1. Crear repositorio ECR
echo "[1/6] Creando repositorio ECR..."
aws ecr create-repository --repository-name $ECR_REPO_NAME --region $AWS_REGION 2>/dev/null || true

# 2. Construir y subir imagen Docker
echo "[2/6] Construyendo imagen Docker..."
docker build -t $ECR_REPO_NAME -f docker/Dockerfile .

echo "Iniciando sesión en ECR..."
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

echo "Taggeando imagen..."
docker tag $ECR_REPO_NAME:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO_NAME:latest

echo "Subiendo imagen a ECR..."
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO_NAME:latest

# 3. Crear cluster ECS
echo "[3/6] Creando cluster ECS..."
aws ecs create-cluster --cluster-name $ECS_CLUSTER_NAME --region $AWS_REGION || true

# 4. Registrar task definition
echo "[4/6] Registrando task definition..."
sed "s/ACCOUNT_ID/$AWS_ACCOUNT_ID/g; s/REGION/$AWS_REGION/g" task-definition.json > task-definition-final.json
aws ecs register-task-definition --cli-input-json file://task-definition-final.json --region $AWS_REGION

# 5. Crear bucket S3
echo "[5/6] Creando bucket S3..."
BUCKET_NAME="etl-excel-bucket-$AWS_ACCOUNT_ID"
aws s3 mb s3://$BUCKET_NAME --region $AWS_REGION || true

# 6. Crear archivo Excel de prueba
echo "[6/6] Creando archivo de prueba..."
python3 -c "
import pandas as pd
df = pd.DataFrame({
    'id': [1],
    'nombre': ['Prueba Fargate'],
    'edad': [30],
    'email': ['test@fargate.com'],
    'departamento': ['TI']
})
df.to_excel('sample.xlsx', index=False)
print('✅ sample.xlsx creado')
"

# Subir archivo de prueba
aws s3 cp sample.xlsx s3://$BUCKET_NAME/input/

echo ""
echo "✅ Despliegue completado!"
echo ""
echo "📋 Información importante:"
echo "  Bucket S3: s3://$BUCKET_NAME"
echo "  ECR Repository: $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO_NAME"
echo "  ECS Cluster: $ECS_CLUSTER_NAME"
echo ""
echo "🚀 Probar el workflow:"
echo "  aws stepfunctions start-execution --state-machine-arn STATE_MACHINE_ARN --input '{\"bucket\": \"$BUCKET_NAME\", \"key\": \"input/sample.xlsx\"}'"
echo ""
echo "📝 Para ver logs:"
echo "  aws logs describe-log-groups --log-group-name-prefix /ecs/etl-task"