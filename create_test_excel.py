import pandas as pd

# Datos de prueba (solo 1 registro)
data = {
    'nombre': ['Juan Pérez'],
    'edad': [30],
    'email': ['juan@ejemplo.com'],
    'departamento': ['Tecnología'],
    'salario': [50000],
    'fecha_ingreso': ['2024-01-15']
}

df = pd.DataFrame(data)
df.to_excel('test_input.xlsx', index=False)

print("✅ Archivo test_input.xlsx creado con 1 registro")
print("\nContenido:")
print(df.to_string())