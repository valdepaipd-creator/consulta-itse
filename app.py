import streamlit as st
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="Gestión ITSE Nacional", layout="wide")

@st.cache_data
def load_data():
    # 1. CARGA DE BASES (Asegura estos nombres en tu PC)
    df_l = pd.read_csv("consolidado_lima.csv", encoding='latin-1')
    df_p = pd.read_csv("consolidado_provincias.csv", encoding='latin-1')
    
    df_l['ZONA'] = 'LIMA'
    df_p['ZONA'] = 'PROVINCIAS'
    
    # 2. UNIFICACIÓN
    df = pd.concat([df_l, df_p], ignore_index=True, sort=False)
    
    # 3. LÓGICA DE ALERTAS
    hoy = pd.Timestamp(datetime.now().date())
    
    def aplicar_reglas(row):
        # Campos comunes
        prob_est = str(row.get('PROBLEMAS ESTRUCTURALES', '')).upper().strip()
        itse_status = str(row.get('ITSE', '')).upper().strip()
        
        # REGLA GENERAL: SIN ITSE
        if prob_est == 'SI' or itse_status == 'SIN ITSE':
            return "SIN ITSE"
        
        # REGLAS ESPECÍFICAS SEGÚN ZONA
        if row['ZONA'] == 'LIMA':
            f_limite = pd.to_datetime(row.get('FECHA LIMITE'), errors='coerce')
            if pd.notnull(f_limite):
                return "VIGENTE" if (f_limite - hoy).days > 0 else "VENCIDO"
                
        elif row['ZONA'] == 'PROVINCIAS':
            f_ven_itse = pd.to_datetime(row.get('FVEN ITSE'), errors='coerce')
            f_limite_p = pd.to_datetime(row.get('FECHA LIMITE'), errors='coerce')
            
            # Prioridad FVEN ITSE
            if pd.notnull(f_ven_itse):
                return "ITSE VIGENTE" if (f_ven_itse - hoy).days > 0 else "ITSE VENCIDO"
            # Si no hay FVEN, revisa FECHA LIMITE
            elif pd.notnull(f_limite_p):
                return "VIGENTE" if (f_limite_p - hoy).days > 0 else "VENCIDO"
        
        return "SIN DATOS"

    df['ALERTA'] = df.apply(aplicar_reglas, axis=1)
    return df.fillna("-")

# --- INTERFAZ ---
df = load_data()

st.title("🇵🇪 Sistema de Consulta Nacional ITSE")

# Buscador y Filtros
busqueda = st.text_input("🔍 Buscar por local, dirección o código:", "")
st.sidebar.header("Filtros")
filtro_zona = st.sidebar.multiselect("Zona:", df['ZONA'].unique(), default=df['ZONA'].unique())
filtro_alerta = st.sidebar.multiselect("Estado Alerta:", df['ALERTA'].unique(), default=df['ALERTA'].unique())

# Aplicar Filtros
df_res = df[(df['ZONA'].isin(filtro_zona)) & (df['ALERTA'].isin(filtro_alerta))]

if busqueda:
    mask = df_res.apply(lambda r: r.astype(str).str.contains(busqueda, case=False).any(), axis=1)
    df_res = df_res[mask]

# Colores para la tabla
def style_alerta(val):
    color = 'white'
    if "VENCIDO" in val or "SIN ITSE" in val: color = '#FFCCCC' # Rojo suave
    elif "VIGENTE" in val: color = '#CCFFCC' # Verde suave
    return f'background-color: {color}'

st.write(f"Mostrando {len(df_res)} registros.")

st.dataframe(df_res.style.applymap(style_alerta, subset=['ALERTA']), use_container_width=True)
