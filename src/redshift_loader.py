import psycopg2
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class RedshiftLoader:
    """Manejador para carga de datos en Redshift"""
    
    def __init__(self, host, port, database, user, password):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.conn = None
    
    def connect(self):
        """Conecta a Redshift"""
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            logger.info("✅ Conectado a Redshift")
        except Exception as e:
            logger.error(f"Error conectando a Redshift: {str(e)}")
            raise
    
    def create_table_if_not_exists(self):
        """Crea tabla si no existe"""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS etl_registros (
            id INT IDENTITY(1,1) PRIMARY KEY,
            nombre VARCHAR(200),
            edad INT,
            email VARCHAR(200),
            departamento VARCHAR(100),
            fecha_proceso TIMESTAMP,
            fuente VARCHAR(500),
            fecha_carga TIMESTAMP DEFAULT GETDATE()
        )
        """
        
        try:
            with self.conn.cursor() as cur:
                cur.execute(create_table_sql)
                self.conn.commit()
                logger.info("✅ Tabla etl_registros verificada/creada")
        except Exception as e:
            logger.error(f"Error creando tabla: {str(e)}")
            raise
    
    def insert_record(self, record):
        """Inserta un registro en Redshift"""
        insert_sql = """
        INSERT INTO etl_registros (
            nombre, edad, email, departamento, fecha_proceso, fuente
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """
        
        try:
            with self.conn.cursor() as cur:
                cur.execute(insert_sql, (
                    record.get('nombre', ''),
                    record.get('edad', 0),
                    record.get('email', ''),
                    record.get('departamento', ''),
                    record.get('fecha_proceso', datetime.now()),
                    record.get('fuente', '')
                ))
                self.conn.commit()
                logger.info(f"✅ Registro insertado: {record.get('nombre')}")
        except Exception as e:
            logger.error(f"Error insertando registro: {str(e)}")
            self.conn.rollback()
            raise
    
    def close(self):
        """Cierra conexión"""
        if self.conn:
            self.conn.close()
            logger.info("Conexión a Redshift cerrada")