import logging
from urllib.parse import quote
import prison
from configs.utils.db_utils import SupersetDatabaseUtils

FILTER_PARAM_PREFIX = 'filter-'
logger = logging.getLogger(__name__)

class SupersetResourceUtils:

    @staticmethod
    def build_view_menu_name(analytics_db_name, analytics_db_schema_name, datasource):
        return f"[{analytics_db_name}].[{datasource.name.split(analytics_db_schema_name + '.')[1]}](id:{datasource.id})"

    @staticmethod
    def find_permission_view_menu(sm, analytics_db_name, analytics_db_schema_name, datasource):
        permission_name = "datasource_access"
        view_menu_name = SupersetResourceUtils.build_view_menu_name(analytics_db_name, analytics_db_schema_name, datasource)
        return sm.find_permission_view_menu(permission_name, view_menu_name)

    @staticmethod
    def build_rls_for_org_id_and_debt_position_type_org_id(organization_id, debt_position_type_org_ids_string):
        return f"organization_id = '{organization_id}' and debt_position_type_org_id in ({debt_position_type_org_ids_string})"

    @staticmethod
    def build_rls_for_org_id(organization_id):
        return f"organization_id = '{organization_id}'"

    @staticmethod
    def build_native_filters_query(dashboard_id, request_args):
        """Return the native_filters URL suffix, or an empty string if no filters apply."""
        requested = {}
        for key, value in request_args.items():
            if key.startswith(FILTER_PARAM_PREFIX) and value:
                column_param = key[len(FILTER_PARAM_PREFIX):]
                requested[column_param] = value

        if not requested:
            return ''

        filter_ids = SupersetDatabaseUtils.fetch_native_filter_ids_by_column(dashboard_id)

        # Map URL-friendly names to the original dataset column names.
        columns_by_param = {column.replace('_', '-'): column for column in filter_ids}
        native_filters = {}
        for column_param, raw_value in requested.items():
            column = columns_by_param.get(column_param)
            if column is None:
                logger.debug('No native filter for "%s" in dashboard %s', column_param, dashboard_id)
                continue
            filter_id = filter_ids[column]
            value = int(raw_value) if raw_value.isdigit() else raw_value
            native_filters[filter_id] = {
                'id': filter_id,
                'extraFormData': {'filters': [{'col': column, 'op': 'IN', 'val': [value]}]},
                'filterState': {'label': raw_value, 'value': [value]},
                'ownState': {},
            }

        if not native_filters:
            return ''

        # Superset expects Rison encoded as a single URL query parameter value.
        return '?native_filters=' + quote(prison.dumps(native_filters), safe='')

    @staticmethod
    def resolve_dashboard_landing_url(default_url, request_args):
        """Resolve the dashboard requested via 'dashboard-title' (plus optional filters), or return default_url."""
        dashboard_title = request_args.get('dashboard-title')
        if not dashboard_title:
            return default_url
        try:
            dashboard_id = SupersetDatabaseUtils.fetch_dashboard_id_by_title(dashboard_title)
            if not dashboard_id:
                logger.debug('Dashboard title "%s" not found', dashboard_title)
                return default_url
            filters_query = SupersetResourceUtils.build_native_filters_query(dashboard_id, request_args)
            return f"/superset/dashboard/{dashboard_id}/{filters_query}"
        except Exception as e:
            logger.debug('Unable to resolve dashboard landing url: %s', e)
            return default_url
