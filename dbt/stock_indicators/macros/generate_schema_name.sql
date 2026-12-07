{# Use the folder schema exactly (staging / marts / reporting) instead of dbt's default
   "dbt_marts" naming, so tables are marts.fct_indicators as in the project guide. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
