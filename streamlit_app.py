import streamlit as st

st.title("Hidrología")
st.write(
    "Let's go."
)
import math

# =====================================================================
# 1. CONFIGURACIÓN Y TÍTULO DE LA APP
# =====================================================================
st.set_page_config(page_title="Energía Disponible Evaporación", layout="centered")
st.title("Estimación de la Energía Disponible para el Proceso de Evaporación ($A$)")

# Texto introductorio solicitado por el usuario
st.markdown("""
La energía disponible en la superficie terrestre es normalmente el control primario de la evaporación 
desde superficies libres de agua así como para la evaporación desde un campo cubierto de algún cultivo de referencia. 

Generalmente para el uso de métodos o técnicas para estimar la cantidad de evaporación, es necesaria la 
estimación preliminar de la energía disponible.
""")
st.markdown("---")

# Variable de control para validar el flujo completo
puede_calcular = True

# =====================================================================
# 2. BLOQUE DE ENTRADA: PREGUNTAS DE DISPONIBILIDAD DE DATOS
# =====================================================================
st.subheader("📋 Disponibilidad de Información")

# Pregunta primaria del Algoritmo
tiene_Rn = st.selectbox("¿Se dispone de mediciones locales de la radiación neta ($R_n$)?", ["No", "Sí"])

# Inicialización de variables clave
Rn_mj = 0.0
T_media = 0.0

if tiene_Rn == "Sí":
    st.markdown("### Parámetros para Radiación Neta Directa")
    Rn_mj = st.number_input("Radiación neta ($R_n$) [MJ · m⁻² · día⁻¹]", value=0.0, step=1.0)
    T_media = st.number_input("Temperatura media del aire ($T$) [°C]", value=20.0, step=1.0)
    
    if Rn_mj <= 0:
        st.error("❌ Error: La radiación neta ($R_n$) debe ser un valor mayor a cero.")
        puede_calcular = False
else:
    # Si NO tiene Rn, el algoritmo pregunta por la radiación solar incidente (St)
    tiene_St = st.selectbox("¿Se dispone de mediciones locales de la radiación solar incidente ($S_t$)?", ["No", "Sí"])
    
    if tiene_St == "No":
        # Si NO tiene St, el algoritmo pregunta por las horas de sol (n)
        tiene_n = st.selectbox("¿Se dispone de registros de horas de sol ($n$)?", ["No", "Sí"])
        if tiene_n == "No":
            # Si no tiene Rn, ni St, ni n -> El algoritmo colapsa y arroja la recomendación alternativa
            st.error("⛔ No se dispone de información suficiente para calcular la energía disponible para la evaporación.")
            st.warning("💡 **Recomendación:** Por ello, se recomienda estimar la evaporación desde un tanque evaporímetro.")
            st.stop() # Detiene la ejecución de la app aquí

# =====================================================================
# 3. CAPTURA DE INPUTS GEOGRÁFICOS Y CLIMÁTICOS (Si no se tiene Rn directo)
# =====================================================================
if tiene_Rn == "No":
    st.markdown("### Parámetros Geográficos y Atmosféricos Básicos")
    
    T_media = st.number_input("Temperatura media del aire ($T$) [°C]", value=20.0, step=0.5)
    
    # El día juliano tiene un rango estricto de 1 a 365
    J = st.number_input("Número de día Juliano ($J$) [adimensional]", value=1, min_value=1, max_value=365, step=1)
    st.caption("Significado: Código numérico del día del año (Ej: 1 para el 1 de enero, 365 para el 31 de diciembre).")
    
    # Latitud en grados, luego se convertirá a radianes
    lat_grados = st.number_input("Latitud del lugar ($\phi$) [grados]", value=0.0, min_value=-90.0, max_value=90.0, step=1.0)
    st.caption("Significado: Ubicación respecto al ecuador. Valores positivos para el Hemisferio Norte y negativos para el Sur.")
    phi = math.radians(lat_grados) # Conversión matemática a radianes
    
    # Cálculo de variables astronómicas previas necesarias para los caminos alternos
    # Declinación solar (delta)
    delta = 0.4093 * math.sin(((2 * math.pi / 365) * J) - 1.405)
    
    # Ángulo de horas de atardecer (Ws)
    try:
        Ws = math.acos(-math.tan(phi) * math.tan(delta))
    except ValueError:
        st.error("❌ Error matemático: Combinación de latitud y día del año genera condiciones de noche/día polar permanente.")
        puede_calcular = False

    if puede_calcular:
        # Máxima horas de luz posibles (N) - Ecuación 1
        N = (24 / math.pi) * Ws
        # Distancia relativa tierra-sol (dr)
        dr = 1 + 0.033 * math.cos((2 * math.pi / 365) * J)
        # Radiación solar extraterrestre (So) en mm/día - Ecuación 2
        So_mm = 15.392 * dr * (Ws * math.sin(phi) * math.sin(delta) + math.cos(phi) * math.cos(delta) * math.sin(Ws))
        
        # Calor latente de vaporización (lv) para conversiones
        lv = 2.501 - (0.002361 * T_media)
        # Convertimos So a MJ/m²/día multiplicando por el calor latente
        So_mj = So_mm * lv

    # --- RAMA: CÁLCULO DE St MEDIANTE HORAS DE SOL ---
    if tiene_St == "No" and puede_calcular:
        st.markdown("### Estimación de Radiación Solar Incidentes ($S_t$)")
        n_sol = st.number_input("Horas de sol registradas ($n$) [horas]", value=0.0, min_value=0.0, max_value=float(N), step=0.5)
        st.caption(f"Nota: Para tus condiciones, el valor máximo de horas de luz posibles ($N$) es de {N:.2f} horas.")
        
        # Selección de coeficientes de Angstrom (as, bs)
        usar_defecto_angstrom = st.checkbox("Usar coeficientes de Angstrom por defecto ($a_s=0.25, b_s=0.50$)", value=True)
        if usar_defecto_angstrom:
            a_s, b_s = 0.25, 0.50
        else:
            a_s = st.number_input("Coeficiente $a_s$ [adimensional]", value=0.25, step=0.01)
            b_s = st.number_input("Coeficiente $b_s$ [adimensional]", value=0.50, step=0.01)
            
        # Cálculo de St según fórmula de la imagen
        St_mj = (a_s + b_s * (n_sol / N)) * So_mj
    
    # --- RAMA: St INGRESADA POR EL USUARIO ---
    elif tiene_St == "Sí" and puede_calcular:
        st.markdown("### Ingreso de Radiación Solar Incidente")
        St_mj = st.number_input("Radiación solar incidente de onda corta ($S_t$) [MJ · m⁻² · día⁻¹]", value=0.0, step=1.0)
        if St_mj <= 0:
            st.error("❌ Error: El valor de $S_t$ debe ser mayor a cero.")
            puede_calcular = False
        # Para continuar el flujo de nubosidad, asumimos los coeficientes estándar de Angstrom para deducir Sto
        a_s, b_s = 0.25, 0.50

    # --- CÁLCULO DE RADIACIÓN NETA DE ONDA CORTA (Sn) ---
    if puede_calcular:
        st.markdown("### Selección de Albedo ($\alpha$)")
        opcion_albedo = st.selectbox(
            "Seleccione el tipo de cobertura para asignar el albedo:",
            ["Agua libre (0.08)", "Foresta (0.11 - 0.16)", "Cultivos tallo largo / Caña (0.15 - 0.20)", 
             "Cereales / Cultivos cortos / Pastos (0.20 - 0.26)", "Suelo desnudo húmedo (0.10)", 
             "Suelo desnudo seco (0.35)", "Ingresar valor manualmente"]
        )
        
        # Mapeo de valores según la tabla de la imagen
        if "Agua libre" in opcion_albedo: albedo = 0.08
        elif "Foresta" in opcion_albedo: albedo = 0.13
        elif "tallo largo" in opcion_albedo: albedo = 0.17
        elif "Cereales" in opcion_albedo: albedo = 0.23
        elif "húmedo" in opcion_albedo: albedo = 0.10
        elif "seco" in opcion_albedo: albedo = 0.35
        else:
            albedo = st.number_input("Albedo personalizado ($\alpha$) [adimensional]", value=0.23, min_value=0.0, max_value=1.0, step=0.01)
            
        Sn_mj = St_mj * (1 - albedo)

        # --- SEGUNDA IMAGEN: CÁLCULO DE RADIACIÓN NETA DE ONDA LARGA (Ln) ---
        st.markdown("### Parámetros para Radiación de Onda Larga ($L_n$)")
        tiene_Td = st.selectbox("¿Se dispone de datos de temperatura a punto de rocío ($T_d$)?", ["No", "Sí"])
        
        e_presion = 0.0
        calcular_e_por_formula = True

        if tiene_Td == "Sí":
            Td = st.number_input("Temperatura de punto de rocío ($T_d$) [°C]", value=10.0, step=1.0)
            # Ecuación estándar para obtener la presión de vapor 'e' a partir de una temperatura
            e_presion = 0.6108 * math.exp((17.27 * Td) / (Td + 237.3))
        else:
            tiene_Tmin = st.selectbox("¿Se dispone de la temperatura mínima del aire ($T_{min}$)?", ["No", "Sí"])
            if tiene_Tmin == "Sí":
                Tmin = st.number_input("Temperatura mínima del aire ($T_{min}$) [°C]", value=10.0, step=1.0)
                e_presion = 0.6108 * math.exp((17.27 * Tmin) / (Tmin + 237.3))
            else:
                # Si no tiene Td ni Tmin -> usa la ecuación directa en función de T media (Ecuación inferior de la Imagen 2)
                emisividad_neta = -0.02 + 0.261 * math.exp(-7.77e-4 * (T_media ** 2))
                calcular_e_por_formula = False

        # Si se usó Td o Tmin, se calcula la emisividad neta usando los coeficientes ae y be fijados en el diagrama
        if calcular_e_por_formula:
            a_e, b_e = 0.34, -0.14
            emisividad_neta = a_e + b_e * math.sqrt(e_presion)

        # Selección de coeficientes de nubosidad según clima (Imagen 2)
        clima = st.selectbox("Seleccione el tipo de clima (Coeficientes de nubosidad):", ["Áreas húmedas", "Áreas áridas"])
        if clima == "Áreas áridas":
            a_c, b_c = 1.35, -0.35
        else:
            a_c, b_c = 1.00, 0.00

        # Cálculo de radiación de cielo claro (Sto) e índice de nubosidad (f)
        Sto_mj = (a_s + b_s) * So_mj
        # Validar división por cero
        factor_f = a_c * (St_mj / Sto_mj) + b_c if Sto_mj > 0 else 0.0
        
        # Constante de Stefan-Boltzmann dada explícitamente en la Imagen 2
        sigma = 4.903e-9 
        # Temperatura absoluta en Kelvin
        T_kelvin = T_media + 273.2
        
        # Cálculo final de Ln y composición de Rn
        Ln_mj = -factor_f * emisividad_neta * sigma * (T_kelvin ** 4)
        Rn_mj = Sn_mj + Ln_mj

# =====================================================================
# 4. BLOQUE DE ADVECCIÓN Y CÁLCULO FINAL DE "A" (Unión de todos los caminos)
# =====================================================================
if puede_calcular:
    st.markdown("---")
    st.subheader("🌀 Análisis de Energía por Advección")
    
    requiere_Ah = st.selectbox("¿Se requiere estimar la energía por advección ($A_h$)?", ["No", "Sí"])
    
    # Calor latente necesario para la conversión final (en caso no se haya calculado antes)
    lv = 2.501 - (0.002361 * T_media)
    
    if requiere_Ah == "Sí":
        st.markdown("### Parámetros de Entrada para Advección")
        col1, col2 = st.columns(2)
        with col1:
            qi = col2.number_input("Caudal de entrada por unidad de área ($q_i$) [mm]", value=0.0, step=1.0)
            qo = col1.number_input("Caudal de salida por unidad de área ($q_o$) [mm]", value=0.0, step=1.0)
            P  = col2.number_input("Precipitación sobre el espejo de agua ($P$) [mm]", value=0.0, step=1.0)
        with col2:
            Ti = col1.number_input("Temperatura del caudal de entrada ($T_i$) [°C]", value=15.0, step=1.0)
            To = col2.number_input("Temperatura del caudal de salida ($T_o$) [°C]", value=15.0, step=1.0)
            Tp = col1.number_input("Temperatura de la precipitación ($T_p$) [°C]", value=15.0, step=1.0)
            
        # Fórmula de Ah en MJ · m⁻² · día⁻¹ establecida en la Imagen 1
        Ah_mj = 4.19e-3 * (qi * Ti - qo * To + P * Tp)
        
        # Energía disponible total en mm/día combinando ambos términos y dividiendo por lv
        A_final = (Rn_mj + Ah_mj) / lv
    else:
        # Si no hay advección, el sistema es puramente gobernado por la Radiación Neta
        A_final = Rn_mj / lv

    # =====================================================================
    # 5. PRESENTACIÓN DE RESULTADOS Y CONCLUSIÓN
    # =====================================================================
    st.markdown("---")
    st.subheader("🚀 Resultado del Cálculo")
    
    # Muestra de métricas destacadas en pantalla
    col_res1, col_res2 = st.columns(2)
    col_res1.metric(label="Radiación Neta Resultante ($R_n$)", value=f"{Rn_mj:.3f} MJ/m²/día")
    col_res2.metric(label="Energía Disponible Total ($A$)", value=f"{A_final:.3f} mm/día")
    
    # Texto de conclusión dinámico solicitado
    st.success(f"**Conclusión:** Según el algoritmo de balance de energía, la energía disponible para la evaporación ($A$) es de **{A_final:.3f}** mm/día.")
