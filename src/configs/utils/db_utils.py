from superset import db
import json
import logging
from enum import Enum

logger = logging.getLogger(__name__)

class DatasourceEnum(str, Enum):
    ASSESSMENT_CLASSIFICATION = "v_assessment_classified"
    ACCESS_MONITORING = "v_access_monitoring"
    FLOW_FILE_MONITORING = "v_flow_file_monitoring"
    SEND_NOTIFICATION_STATUS = "v_send_notification_status"

class SupersetDatabaseUtils:
    @staticmethod
    def fetch_row_level_security(rls_name):
        from superset.connectors.sqla.models import RowLevelSecurityFilter

        return (
            db.session.query(RowLevelSecurityFilter)
            .filter_by(name=rls_name)
            .first()
        )

    @staticmethod
    def fetch_dashboard_id_by_title(dashboard_title):
        from superset.models.dashboard import Dashboard

        dashboard = (
            db.session.query(Dashboard)
            .filter(Dashboard.dashboard_title == dashboard_title)
            .first()
        )
        return dashboard.id if dashboard else None

    @staticmethod
    def fetch_native_filter_ids_by_column(dashboard_id):
        from superset.models.dashboard import Dashboard

        dashboard = db.session.query(Dashboard).filter(Dashboard.id == dashboard_id).first()
        if not dashboard or not dashboard.json_metadata:
            return {}

        try:
            filters = json.loads(dashboard.json_metadata).get('native_filter_configuration', [])
        except ValueError:
            logger.warning(f'Invalid json_metadata for dashboard {dashboard_id}')
            return {}

        filter_ids_by_column = {}
        for native_filter in filters:
            targets = native_filter.get('targets') or [{}]
            column = targets[0].get('column') or {}
            column_name = column.get('name')

            if column_name:
                filter_ids_by_column[column_name] = native_filter['id']

        return filter_ids_by_column

    @staticmethod
    def fetch_superset_datasource(database_name, schema, datasource_name):
        from superset.models.core import Database
        from superset.connectors.sqla.models import SqlaTable

        database = db.session.query(Database).filter_by(database_name=database_name).first()
        if not database:
            logger.warning(f'Database {database_name} not found')
            return None

        datasource = (
            db.session.query(SqlaTable)
            .filter_by(
                table_name=datasource_name,
                schema=schema,
                database_id=database.id
            ).first()
        )
        if not datasource:
            logger.warning(f'Datasource {datasource_name} not found in schema {schema} of database {database_name}')
            return None
        return datasource

    @staticmethod
    def fetch_all_datasource_id_in_set(analytics_db_name, analytics_db_schema_name, datasource_name_set):
        datasource_list = [
            SupersetDatabaseUtils.fetch_superset_datasource(analytics_db_name, analytics_db_schema_name, datasource_name)
            for datasource_name in datasource_name_set
        ]
        return [datasource.id for datasource in datasource_list if datasource is not None]