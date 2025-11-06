"""
Database connection and operations for campaign management.
"""
import mysql.connector
from mysql.connector import Error
from typing import Optional, Dict, List, Any
from utils.config import Config
import logging

logger = logging.getLogger(__name__)

class Database:
    """MySQL database handler."""
    
    def __init__(self):
        self.config = Config()
        self.connection: Optional[mysql.connector.MySQLConnection] = None
    
    def connect(self) -> bool:
        """Establish database connection."""
        try:
            self.connection = mysql.connector.connect(**self.config.mysql_connection_string)
            if self.connection.is_connected():
                logger.info("Successfully connected to MySQL database")
                return True
        except Error as e:
            logger.error(f"Error connecting to MySQL: {e}")
            return False
    
    def disconnect(self):
        """Close database connection."""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            logger.info("MySQL connection closed")
    
    def execute_query(self, query: str, params: Optional[tuple] = None) -> Optional[List[Dict[str, Any]]]:
        """Execute a SELECT query and return results."""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, params or ())
            results = cursor.fetchall()
            cursor.close()
            return results
        except Error as e:
            logger.error(f"Error executing query: {e}")
            return None
    
    def execute_update(self, query: str, params: Optional[tuple] = None) -> bool:
        """Execute an INSERT/UPDATE/DELETE query."""
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params or ())
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            logger.error(f"Error executing update: {e}")
            self.connection.rollback()
            return False
    
    def _check_column_exists(self, table: str, column: str) -> bool:
        """Check if a column exists in a table."""
        try:
            result = self.execute_query(
                f"SELECT COUNT(*) as count FROM INFORMATION_SCHEMA.COLUMNS "
                f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s",
                (table, column)
            )
            return result and result[0]['count'] > 0
        except:
            return False
    
    def _add_column_if_not_exists(self, table: str, column: str, definition: str):
        """Add a column to a table if it doesn't exist."""
        if not self._check_column_exists(table, column):
            try:
                query = f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
                self.execute_update(query)
                logger.info(f"Added column {column} to {table}")
                return True
            except Exception as e:
                logger.error(f"Failed to add column {column} to {table}: {e}")
                return False
        return True
    
    def _add_index_if_not_exists(self, table: str, index_name: str, columns: str):
        """Add an index if it doesn't exist."""
        try:
            result = self.execute_query(
                f"SELECT COUNT(*) as count FROM INFORMATION_SCHEMA.STATISTICS "
                f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND INDEX_NAME = %s",
                (table, index_name)
            )
            if not result or result[0]['count'] == 0:
                query = f"CREATE INDEX {index_name} ON {table} ({columns})"
                self.execute_update(query)
                logger.info(f"Added index {index_name} to {table}")
        except Exception as e:
            logger.warning(f"Could not add index {index_name} to {table}: {e}")
    
    def initialize_schema(self):
        """Initialize database schema."""
        schema_queries = [
            """
            CREATE TABLE IF NOT EXISTS campaigns (
                id INT AUTO_INCREMENT PRIMARY KEY,
                brand_name VARCHAR(255) NOT NULL,
                campaign_name VARCHAR(255) NOT NULL,
                target_audience TEXT,
                target_region VARCHAR(100),
                campaign_message TEXT,
                brand_guidelines TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_brand_name (brand_name),
                INDEX idx_target_region (target_region),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS campaign_products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                campaign_id INT NOT NULL,
                product_name VARCHAR(255) NOT NULL,
                product_description TEXT,
                product_category VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE,
                INDEX idx_campaign_id (campaign_id),
                INDEX idx_product_name (product_name)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS campaign_assets (
                id INT AUTO_INCREMENT PRIMARY KEY,
                campaign_id INT NOT NULL,
                product_id INT,
                asset_type VARCHAR(50) NOT NULL,
                asset_path VARCHAR(500),
                asset_source VARCHAR(50),
                metadata JSON,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES campaign_products(id) ON DELETE CASCADE,
                INDEX idx_campaign_id (campaign_id),
                INDEX idx_product_id (product_id),
                INDEX idx_asset_type (asset_type)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS generated_content (
                id INT AUTO_INCREMENT PRIMARY KEY,
                campaign_id INT NOT NULL,
                product_id INT,
                aspect_ratio VARCHAR(50) NOT NULL,
                copy_text TEXT,
                description TEXT,
                image_path VARCHAR(500),
                final_image_path VARCHAR(500),
                metadata JSON,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES campaign_products(id) ON DELETE CASCADE,
                INDEX idx_campaign_id (campaign_id),
                INDEX idx_product_id (product_id),
                INDEX idx_aspect_ratio (aspect_ratio)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS campaign_metrics (
                id INT AUTO_INCREMENT PRIMARY KEY,
                campaign_id INT NOT NULL,
                metric_name VARCHAR(100) NOT NULL,
                metric_value DECIMAL(15, 2),
                metric_data JSON,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE,
                INDEX idx_campaign_id (campaign_id),
                INDEX idx_metric_name (metric_name)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS campaign_performance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                campaign_id INT NOT NULL,
                product_id INT,
                aspect_ratio VARCHAR(50) NOT NULL,
                impressions INT DEFAULT 0,
                clicks INT DEFAULT 0,
                conversions INT DEFAULT 0,
                revenue DECIMAL(12, 2) DEFAULT 0,
                spend DECIMAL(12, 2) DEFAULT 0,
                metric_data JSON,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES campaign_products(id) ON DELETE CASCADE,
                INDEX idx_campaign_id (campaign_id),
                INDEX idx_product_id (product_id),
                INDEX idx_aspect_ratio (aspect_ratio)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        ]
        
        for query in schema_queries:
            if not self.execute_update(query):
                logger.error(f"Failed to execute schema query: {query[:50]}...")
                return False
        
        # Migrate existing tables to add new columns
        logger.info("Checking for schema migrations...")
        
        # Add target_region to campaigns if missing
        self._add_column_if_not_exists("campaigns", "target_region", "VARCHAR(100)")
        self._add_index_if_not_exists("campaigns", "idx_target_region", "target_region")
        
        # Add new columns to generated_content
        self._add_column_if_not_exists("generated_content", "product_id", "INT")
        self._add_column_if_not_exists("generated_content", "image_path", "VARCHAR(500)")
        self._add_column_if_not_exists("generated_content", "final_image_path", "VARCHAR(500)")
        
        # Add foreign key for product_id in generated_content if column exists but FK doesn't
        try:
            # Check if foreign key exists
            fk_result = self.execute_query(
                "SELECT COUNT(*) as count FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'generated_content' "
                "AND COLUMN_NAME = 'product_id' AND REFERENCED_TABLE_NAME IS NOT NULL"
            )
            if fk_result and fk_result[0]['count'] == 0:
                # Add foreign key constraint
                self.execute_update(
                    "ALTER TABLE generated_content "
                    "ADD CONSTRAINT fk_generated_content_product "
                    "FOREIGN KEY (product_id) REFERENCES campaign_products(id) ON DELETE CASCADE"
                )
                logger.info("Added foreign key constraint for product_id in generated_content")
        except Exception as e:
            logger.warning(f"Could not add foreign key for product_id: {e}")
        
        # Add indexes if they don't exist
        self._add_index_if_not_exists("generated_content", "idx_product_id", "product_id")
        
        logger.info("Database schema initialized successfully")
        return True

