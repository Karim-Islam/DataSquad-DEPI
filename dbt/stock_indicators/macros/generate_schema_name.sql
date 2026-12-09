{# Use the folder schema exactly (staging / marts / reporting) instead of dbt's default
   "dbt_marts" naming, so tables are marts.fct_indicators as in the project guide. #}
{# Defaults matter: dbt-synapse calls generate_schema_name() with no arguments when it runs tests. #}
{% macro generate_schema_name(custom_schema_name=none, node=none) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
