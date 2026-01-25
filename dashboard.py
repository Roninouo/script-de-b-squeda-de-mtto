"""
Dashboard Streamlit para visualización de tendencias de ofertas de trabajo.

Ejecutar con: streamlit run dashboard.py

Refresh manual con F5 (no auto-refresh).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Configuración de la página
st.set_page_config(
    page_title="Dashboard - Buscador de Ofertas",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Rutas de bases de datos
DB_OFERTAS = Path("data/ofertas.db")
DB_METRICAS = Path("data/metricas.db")


@st.cache_data(ttl=300)  # Cache por 5 minutos
def cargar_ofertas() -> pd.DataFrame:
    """Carga todas las ofertas desde SQLite."""
    if not DB_OFERTAS.exists():
        return pd.DataFrame()
    
    with sqlite3.connect(DB_OFERTAS) as conn:
        df = pd.read_sql_query(
            """
            SELECT id, titulo, empresa, url, fuente, ubicacion, modalidad,
                   tipo_contrato, seniority, salario_min, salario_max, moneda,
                   fecha_publicacion, descripcion_resumen, scraped_at
            FROM ofertas
            ORDER BY scraped_at DESC
            """,
            conn,
        )
    
    # Convertir fechas
    df["scraped_at"] = pd.to_datetime(df["scraped_at"])
    df["fecha"] = df["scraped_at"].dt.date
    
    return df


@st.cache_data(ttl=300)
def cargar_metricas() -> pd.DataFrame:
    """Carga las métricas de scraping."""
    if not DB_METRICAS.exists():
        return pd.DataFrame()
    
    try:
        with sqlite3.connect(DB_METRICAS) as conn:
            # Verificar si existe la tabla
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='metricas_scraping'"
            )
            if not cursor.fetchone():
                return pd.DataFrame()
            
            df = pd.read_sql_query(
                """
                SELECT conector, timestamp, duracion_ms, ofertas_encontradas,
                       ofertas_despues_filtro, errores, exitoso
                FROM metricas_scraping
                ORDER BY timestamp DESC
                """,
                conn,
            )
        
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["fecha"] = df["timestamp"].dt.date
        return df
    except Exception:
        return pd.DataFrame()


def main():
    """Función principal del dashboard."""
    st.title("📊 Dashboard de Ofertas de Trabajo")
    st.markdown("**Buscador automatizado de ofertas de Mantenimiento en México**")
    st.markdown("---")
    
    # Cargar datos
    df_ofertas = cargar_ofertas()
    df_metricas = cargar_metricas()
    
    if df_ofertas.empty:
        st.warning("⚠️ No hay datos disponibles. Ejecuta una búsqueda primero.")
        st.info("Usa el comando: `python run.py buscar`")
        return
    
    # Sidebar - Filtros
    st.sidebar.header("🔍 Filtros")
    
    # Filtro de fechas
    min_fecha = df_ofertas["fecha"].min()
    max_fecha = df_ofertas["fecha"].max()
    
    fecha_inicio, fecha_fin = st.sidebar.date_input(
        "Rango de fechas",
        value=(min_fecha, max_fecha),
        min_value=min_fecha,
        max_value=max_fecha,
    )
    
    # Filtro de fuentes
    fuentes_disponibles = df_ofertas["fuente"].unique().tolist()
    fuentes_seleccionadas = st.sidebar.multiselect(
        "Fuentes",
        options=fuentes_disponibles,
        default=fuentes_disponibles,
    )
    
    # Aplicar filtros
    mask = (
        (df_ofertas["fecha"] >= fecha_inicio) &
        (df_ofertas["fecha"] <= fecha_fin) &
        (df_ofertas["fuente"].isin(fuentes_seleccionadas))
    )
    df_filtrado = df_ofertas[mask]
    
    # Métricas principales (KPIs)
    st.header("📈 Métricas Generales")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Total Ofertas",
            value=f"{len(df_filtrado):,}",
            delta=f"{len(df_filtrado[df_filtrado['fecha'] == max_fecha]):+d} hoy" if not df_filtrado.empty else None,
        )
    
    with col2:
        ofertas_semana = len(df_filtrado[df_filtrado["fecha"] >= (datetime.now().date() - timedelta(days=7))])
        st.metric(
            label="Última Semana",
            value=f"{ofertas_semana:,}",
        )
    
    with col3:
        promedio_salario = df_filtrado["salario_min"].mean()
        if pd.notna(promedio_salario):
            st.metric(
                label="Salario Promedio",
                value=f"${promedio_salario:,.0f}",
            )
        else:
            st.metric(label="Salario Promedio", value="N/D")
    
    with col4:
        st.metric(
            label="Fuentes Activas",
            value=len(fuentes_seleccionadas),
        )
    
    st.markdown("---")
    
    # Gráficas principales
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.subheader("📅 Ofertas por Día")
        ofertas_por_dia = df_filtrado.groupby("fecha").size().reset_index(name="cantidad")
        
        if not ofertas_por_dia.empty:
            fig_dia = px.line(
                ofertas_por_dia,
                x="fecha",
                y="cantidad",
                markers=True,
                title="Evolución diaria de ofertas encontradas",
            )
            fig_dia.update_layout(
                xaxis_title="Fecha",
                yaxis_title="Cantidad de Ofertas",
                showlegend=False,
            )
            st.plotly_chart(fig_dia, use_container_width=True)
        else:
            st.info("Sin datos para mostrar")
    
    with col_right:
        st.subheader("🏢 Ofertas por Fuente")
        ofertas_por_fuente = df_filtrado["fuente"].value_counts().reset_index()
        ofertas_por_fuente.columns = ["fuente", "cantidad"]
        
        if not ofertas_por_fuente.empty:
            fig_fuente = px.pie(
                ofertas_por_fuente,
                values="cantidad",
                names="fuente",
                title="Distribución por portal de empleo",
                hole=0.4,
            )
            st.plotly_chart(fig_fuente, use_container_width=True)
        else:
            st.info("Sin datos para mostrar")
    
    st.markdown("---")
    
    # Segunda fila de gráficas
    col_left2, col_right2 = st.columns(2)
    
    with col_left2:
        st.subheader("💰 Distribución Salarial")
        df_con_salario = df_filtrado[df_filtrado["salario_min"].notna()]
        
        if not df_con_salario.empty:
            fig_salario = px.histogram(
                df_con_salario,
                x="salario_min",
                nbins=20,
                title="Distribución de salarios mínimos",
                labels={"salario_min": "Salario Mínimo (MXN)"},
            )
            fig_salario.update_layout(
                xaxis_title="Salario Mínimo (MXN)",
                yaxis_title="Cantidad de Ofertas",
            )
            st.plotly_chart(fig_salario, use_container_width=True)
        else:
            st.info("No hay datos de salario disponibles")
    
    with col_right2:
        st.subheader("📍 Top 10 Ubicaciones")
        top_ubicaciones = df_filtrado["ubicacion"].value_counts().head(10).reset_index()
        top_ubicaciones.columns = ["ubicacion", "cantidad"]
        
        if not top_ubicaciones.empty:
            fig_ubicacion = px.bar(
                top_ubicaciones,
                x="cantidad",
                y="ubicacion",
                orientation="h",
                title="Ubicaciones con más ofertas",
            )
            fig_ubicacion.update_layout(
                xaxis_title="Cantidad de Ofertas",
                yaxis_title="",
                yaxis=dict(autorange="reversed"),
            )
            st.plotly_chart(fig_ubicacion, use_container_width=True)
        else:
            st.info("Sin datos de ubicación")
    
    st.markdown("---")
    
    # Métricas de rendimiento de conectores
    if not df_metricas.empty:
        st.header("⚡ Rendimiento de Conectores")
        
        col_m1, col_m2 = st.columns(2)
        
        with col_m1:
            st.subheader("📊 Tasa de Éxito")
            tasa_exito = df_metricas.groupby("conector")["exitoso"].mean() * 100
            tasa_exito = tasa_exito.reset_index()
            tasa_exito.columns = ["conector", "tasa_exito"]
            
            fig_tasa = px.bar(
                tasa_exito,
                x="conector",
                y="tasa_exito",
                title="Porcentaje de ejecuciones exitosas",
                color="tasa_exito",
                color_continuous_scale=["red", "yellow", "green"],
            )
            fig_tasa.update_layout(
                xaxis_title="Conector",
                yaxis_title="Tasa de Éxito (%)",
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig_tasa, use_container_width=True)
        
        with col_m2:
            st.subheader("⏱️ Tiempo de Respuesta")
            tiempo_promedio = df_metricas.groupby("conector")["duracion_ms"].mean()
            tiempo_promedio = tiempo_promedio.reset_index()
            tiempo_promedio.columns = ["conector", "tiempo_ms"]
            
            fig_tiempo = px.bar(
                tiempo_promedio,
                x="conector",
                y="tiempo_ms",
                title="Tiempo promedio de ejecución (ms)",
            )
            fig_tiempo.update_layout(
                xaxis_title="Conector",
                yaxis_title="Duración (ms)",
            )
            st.plotly_chart(fig_tiempo, use_container_width=True)
        
        # Ofertas por día por conector
        st.subheader("📈 Ofertas por Día por Conector")
        ofertas_dia_conector = df_metricas.groupby(["fecha", "conector"])["ofertas_encontradas"].sum().reset_index()
        
        if not ofertas_dia_conector.empty:
            fig_tendencia = px.line(
                ofertas_dia_conector,
                x="fecha",
                y="ofertas_encontradas",
                color="conector",
                markers=True,
                title="Tendencia de ofertas encontradas por conector",
            )
            fig_tendencia.update_layout(
                xaxis_title="Fecha",
                yaxis_title="Ofertas Encontradas",
            )
            st.plotly_chart(fig_tendencia, use_container_width=True)
    
    st.markdown("---")
    
    # Tabla de ofertas recientes
    st.header("📋 Ofertas Recientes")
    
    # Selector de cantidad
    num_mostrar = st.selectbox(
        "Mostrar últimas:",
        options=[10, 25, 50, 100],
        index=0,
    )
    
    df_mostrar = df_filtrado.head(num_mostrar)[
        ["titulo", "empresa", "fuente", "ubicacion", "salario_min", "scraped_at", "url"]
    ].copy()
    
    df_mostrar["salario_min"] = df_mostrar["salario_min"].apply(
        lambda x: f"${x:,.0f}" if pd.notna(x) else "N/D"
    )
    df_mostrar["scraped_at"] = df_mostrar["scraped_at"].dt.strftime("%Y-%m-%d %H:%M")
    
    # Renombrar columnas para mostrar
    df_mostrar.columns = ["Título", "Empresa", "Fuente", "Ubicación", "Salario", "Fecha", "URL"]
    
    # Mostrar tabla con links clickeables
    st.dataframe(
        df_mostrar,
        column_config={
            "URL": st.column_config.LinkColumn("Link", display_text="Ver oferta"),
        },
        hide_index=True,
        use_container_width=True,
    )
    
    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style="text-align: center; color: gray; font-size: 0.8em;">
        Buscador de Ofertas de Trabajo - Mantenimiento México<br>
        Actualiza la página (F5) para ver datos nuevos
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
