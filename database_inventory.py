#!/usr/bin/env python3
"""
Database Inventory Tool for SQL Server to Aurora Migration
Discovers and catalogs all database objects for migration validation
"""

import pyodbc
import json
import csv
from datetime import datetime
from typing import Dict, List, Any
import argparse
import os

class DatabaseInventory:
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.inventory = {
            'database_info': {},
            'schemas': [],
            'tables': [],
            'views': [],
            'functions': [],
            'procedures': [],
            'indexes': [],
            'constraints': [],
            'triggers': [],
            'scan_timestamp': datetime.now().isoformat()
        }
    
    def connect(self):
        """Establish database connection"""
        try:
            self.conn = pyodbc.connect(self.connection_string)
            self.cursor = self.conn.cursor()
            print("✓ Connected to SQL Server database")
        except Exception as e:
            print(f"✗ Connection failed: {e}")
            raise
    
    def get_database_info(self):
        """Get basic database information"""
        query = """
        SELECT 
            DB_NAME() as database_name,
            SERVERPROPERTY('ProductVersion') as sql_server_version,
            SERVERPROPERTY('Edition') as sql_server_edition,
            DATABASEPROPERTYEX(DB_NAME(), 'Collation') as collation
        """
        
        self.cursor.execute(query)
        row = self.cursor.fetchone()
        
        self.inventory['database_info'] = {
            'name': row.database_name,
            'version': row.sql_server_version,
            'edition': row.sql_server_edition,
            'collation': row.collation
        }
        print(f"✓ Database info collected: {row.database_name}")
    
    def get_schemas(self):
        """Get all schemas"""
        query = """
        SELECT 
            schema_name,
            schema_id
        FROM information_schema.schemata
        WHERE schema_name NOT IN ('information_schema', 'sys', 'db_owner', 'db_accessadmin', 
                                  'db_securityadmin', 'db_ddladmin', 'db_backupoperator', 
                                  'db_datareader', 'db_datawriter', 'db_denydatareader', 
                                  'db_denydatawriter')
        ORDER BY schema_name
        """
        
        self.cursor.execute(query)
        for row in self.cursor.fetchall():
            self.inventory['schemas'].append({
                'name': row.schema_name,
                'id': row.schema_id
            })
        
        print(f"✓ Found {len(self.inventory['schemas'])} schemas")
    
    def get_tables(self):
        """Get all tables with detailed information"""
        query = """
        SELECT 
            t.table_schema,
            t.table_name,
            t.table_type,
            ISNULL(ep.value, '') as table_description,
            (SELECT COUNT(*) FROM information_schema.columns c 
             WHERE c.table_schema = t.table_schema AND c.table_name = t.table_name) as column_count
        FROM information_schema.tables t
        LEFT JOIN sys.tables st ON st.name = t.table_name
        LEFT JOIN sys.schemas ss ON ss.schema_id = st.schema_id AND ss.name = t.table_schema
        LEFT JOIN sys.extended_properties ep ON ep.major_id = st.object_id AND ep.minor_id = 0 
                                              AND ep.name = 'MS_Description'
        WHERE t.table_type = 'BASE TABLE'
        ORDER BY t.table_schema, t.table_name
        """
        
        self.cursor.execute(query)
        for row in self.cursor.fetchall():
            table_info = {
                'schema': row.table_schema,
                'name': row.table_name,
                'type': row.table_type,
                'description': row.table_description,
                'column_count': row.column_count,
                'columns': self.get_table_columns(row.table_schema, row.table_name),
                'row_count': self.get_table_row_count(row.table_schema, row.table_name)
            }
            self.inventory['tables'].append(table_info)
        
        print(f"✓ Found {len(self.inventory['tables'])} tables")
    
    def get_table_columns(self, schema: str, table: str) -> List[Dict]:
        """Get column information for a specific table"""
        query = """
        SELECT 
            column_name,
            data_type,
            is_nullable,
            column_default,
            character_maximum_length,
            numeric_precision,
            numeric_scale,
            ordinal_position
        FROM information_schema.columns
        WHERE table_schema = ? AND table_name = ?
        ORDER BY ordinal_position
        """
        
        self.cursor.execute(query, schema, table)
        columns = []
        for row in self.cursor.fetchall():
            columns.append({
                'name': row.column_name,
                'data_type': row.data_type,
                'nullable': row.is_nullable == 'YES',
                'default': row.column_default,
                'max_length': row.character_maximum_length,
                'precision': row.numeric_precision,
                'scale': row.numeric_scale,
                'position': row.ordinal_position
            })
        return columns
    
    def get_table_row_count(self, schema: str, table: str) -> int:
        """Get approximate row count for a table"""
        try:
            query = f"SELECT COUNT(*) FROM [{schema}].[{table}]"
            self.cursor.execute(query)
            return self.cursor.fetchone()[0]
        except:
            return 0
    
    def get_views(self):
        """Get all views"""
        query = """
        SELECT 
            table_schema,
            table_name,
            view_definition
        FROM information_schema.views
        ORDER BY table_schema, table_name
        """
        
        self.cursor.execute(query)
        for row in self.cursor.fetchall():
            self.inventory['views'].append({
                'schema': row.table_schema,
                'name': row.table_name,
                'definition': row.view_definition
            })
        
        print(f"✓ Found {len(self.inventory['views'])} views")
    
    def get_functions(self):
        """Get all user-defined functions"""
        query = """
        SELECT 
            SCHEMA_NAME(schema_id) as schema_name,
            name as function_name,
            type_desc,
            create_date,
            modify_date
        FROM sys.objects
        WHERE type IN ('FN', 'IF', 'TF', 'FS', 'FT')
        ORDER BY schema_name, name
        """
        
        self.cursor.execute(query)
        for row in self.cursor.fetchall():
            # Get function definition
            def_query = """
            SELECT definition
            FROM sys.sql_modules
            WHERE object_id = OBJECT_ID(?)
            """
            full_name = f"{row.schema_name}.{row.function_name}"
            self.cursor.execute(def_query, full_name)
            definition_row = self.cursor.fetchone()
            
            self.inventory['functions'].append({
                'schema': row.schema_name,
                'name': row.function_name,
                'type': row.type_desc,
                'created': row.create_date.isoformat() if row.create_date else None,
                'modified': row.modify_date.isoformat() if row.modify_date else None,
                'definition': definition_row.definition if definition_row else None
            })
        
        print(f"✓ Found {len(self.inventory['functions'])} functions")
    
    def get_procedures(self):
        """Get all stored procedures"""
        query = """
        SELECT 
            SCHEMA_NAME(schema_id) as schema_name,
            name as procedure_name,
            type_desc,
            create_date,
            modify_date
        FROM sys.objects
        WHERE type = 'P' AND is_ms_shipped = 0
        ORDER BY schema_name, name
        """
        
        self.cursor.execute(query)
        for row in self.cursor.fetchall():
            # Get procedure definition
            def_query = """
            SELECT definition
            FROM sys.sql_modules
            WHERE object_id = OBJECT_ID(?)
            """
            full_name = f"{row.schema_name}.{row.procedure_name}"
            self.cursor.execute(def_query, full_name)
            definition_row = self.cursor.fetchone()
            
            self.inventory['procedures'].append({
                'schema': row.schema_name,
                'name': row.procedure_name,
                'type': row.type_desc,
                'created': row.create_date.isoformat() if row.create_date else None,
                'modified': row.modify_date.isoformat() if row.modify_date else None,
                'definition': definition_row.definition if definition_row else None
            })
        
        print(f"✓ Found {len(self.inventory['procedures'])} procedures")
    
    def get_indexes(self):
        """Get all indexes"""
        query = """
        SELECT 
            SCHEMA_NAME(t.schema_id) as schema_name,
            t.name as table_name,
            i.name as index_name,
            i.type_desc as index_type,
            i.is_unique,
            i.is_primary_key,
            STRING_AGG(c.name, ', ') WITHIN GROUP (ORDER BY ic.key_ordinal) as columns
        FROM sys.indexes i
        INNER JOIN sys.tables t ON i.object_id = t.object_id
        INNER JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
        INNER JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
        WHERE i.name IS NOT NULL
        GROUP BY SCHEMA_NAME(t.schema_id), t.name, i.name, i.type_desc, i.is_unique, i.is_primary_key
        ORDER BY schema_name, table_name, index_name
        """
        
        self.cursor.execute(query)
        for row in self.cursor.fetchall():
            self.inventory['indexes'].append({
                'schema': row.schema_name,
                'table': row.table_name,
                'name': row.index_name,
                'type': row.index_type,
                'unique': bool(row.is_unique),
                'primary_key': bool(row.is_primary_key),
                'columns': row.columns
            })
        
        print(f"✓ Found {len(self.inventory['indexes'])} indexes")
    
    def get_constraints(self):
        """Get all constraints"""
        query = """
        SELECT 
            SCHEMA_NAME(t.schema_id) as schema_name,
            t.name as table_name,
            con.name as constraint_name,
            con.type_desc as constraint_type,
            col.name as column_name,
            SCHEMA_NAME(rt.schema_id) as referenced_schema,
            rt.name as referenced_table,
            rcol.name as referenced_column
        FROM sys.objects t
        INNER JOIN sys.check_constraints con ON t.object_id = con.parent_object_id
        LEFT JOIN sys.columns col ON con.parent_object_id = col.object_id 
                                   AND con.parent_column_id = col.column_id
        LEFT JOIN sys.foreign_keys fk ON con.object_id = fk.object_id
        LEFT JOIN sys.tables rt ON fk.referenced_object_id = rt.object_id
        LEFT JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
        LEFT JOIN sys.columns rcol ON fkc.referenced_object_id = rcol.object_id 
                                    AND fkc.referenced_column_id = rcol.column_id
        WHERE t.type = 'U'
        
        UNION ALL
        
        SELECT 
            SCHEMA_NAME(t.schema_id) as schema_name,
            t.name as table_name,
            fk.name as constraint_name,
            'FOREIGN_KEY_CONSTRAINT' as constraint_type,
            col.name as column_name,
            SCHEMA_NAME(rt.schema_id) as referenced_schema,
            rt.name as referenced_table,
            rcol.name as referenced_column
        FROM sys.foreign_keys fk
        INNER JOIN sys.tables t ON fk.parent_object_id = t.object_id
        INNER JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
        INNER JOIN sys.columns col ON fkc.parent_object_id = col.object_id 
                                    AND fkc.parent_column_id = col.column_id
        INNER JOIN sys.tables rt ON fkc.referenced_object_id = rt.object_id
        INNER JOIN sys.columns rcol ON fkc.referenced_object_id = rcol.object_id 
                                     AND fkc.referenced_column_id = rcol.column_id
        ORDER BY schema_name, table_name, constraint_name
        """
        
        self.cursor.execute(query)
        for row in self.cursor.fetchall():
            self.inventory['constraints'].append({
                'schema': row.schema_name,
                'table': row.table_name,
                'name': row.constraint_name,
                'type': row.constraint_type,
                'column': row.column_name,
                'referenced_schema': row.referenced_schema,
                'referenced_table': row.referenced_table,
                'referenced_column': row.referenced_column
            })
        
        print(f"✓ Found {len(self.inventory['constraints'])} constraints")
    
    def run_inventory(self):
        """Run complete database inventory"""
        print("Starting database inventory scan...")
        
        self.connect()
        
        try:
            self.get_database_info()
            self.get_schemas()
            self.get_tables()
            self.get_views()
            self.get_functions()
            self.get_procedures()
            self.get_indexes()
            self.get_constraints()
            
            print("\n✓ Database inventory completed successfully!")
            
        finally:
            self.conn.close()
    
    def save_inventory(self, output_dir: str):
        """Save inventory to JSON and CSV files"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Save complete inventory as JSON
        json_file = os.path.join(output_dir, 'database_inventory.json')
        with open(json_file, 'w') as f:
            json.dump(self.inventory, f, indent=2, default=str)
        
        # Save summary as CSV
        csv_file = os.path.join(output_dir, 'inventory_summary.csv')
        with open(csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Object Type', 'Count', 'Details'])
            writer.writerow(['Database', 1, self.inventory['database_info']['name']])
            writer.writerow(['Schemas', len(self.inventory['schemas']), 
                           ', '.join([s['name'] for s in self.inventory['schemas']])])
            writer.writerow(['Tables', len(self.inventory['tables']), 
                           f"Total columns: {sum(t['column_count'] for t in self.inventory['tables'])}"])
            writer.writerow(['Views', len(self.inventory['views']), ''])
            writer.writerow(['Functions', len(self.inventory['functions']), ''])
            writer.writerow(['Procedures', len(self.inventory['procedures']), ''])
            writer.writerow(['Indexes', len(self.inventory['indexes']), ''])
            writer.writerow(['Constraints', len(self.inventory['constraints']), ''])
        
        print(f"✓ Inventory saved to {output_dir}")
        print(f"  - Complete inventory: {json_file}")
        print(f"  - Summary: {csv_file}")

def main():
    parser = argparse.ArgumentParser(description='SQL Server Database Inventory Tool')
    parser.add_argument('--server', required=True, help='SQL Server instance')
    parser.add_argument('--database', required=True, help='Database name')
    parser.add_argument('--username', help='Username (if not using Windows auth)')
    parser.add_argument('--password', help='Password (if not using Windows auth)')
    parser.add_argument('--output', default='./inventory_output', help='Output directory')
    
    args = parser.parse_args()
    
    # Build connection string
    if args.username and args.password:
        conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={args.server};DATABASE={args.database};UID={args.username};PWD={args.password}"
    else:
        conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={args.server};DATABASE={args.database};Trusted_Connection=yes"
    
    # Run inventory
    inventory = DatabaseInventory(conn_str)
    inventory.run_inventory()
    inventory.save_inventory(args.output)

if __name__ == "__main__":
    main()