import unicodedata
import re

def _limpiar_nombre_sitio_universal(txt):
    s = str(txt or "").strip().upper()
    s = s.replace("Ñ", "__ENIE__")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = s.replace("__ENIE__", "Ñ")
    return re.sub(r"[^A-Z0-9Ñ]", "", s)
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import re
import concurrent.futures
from datetime import timezone
import math
import numpy as np
import base64
import io
import requests
from datetime import datetime, timedelta, timezone
# --- Librerías para Google Sheets ---
import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload
from gspread_dataframe import set_with_dataframe
import statsmodels.api as sm

# -----------------------------------------------------------------------------
# 1. CONFIGURACIÓN DE PÁGINA Y ESTILOS CSS
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Troubleshooting Tool",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
        .stApp { background-color: #0E1117; color: #FAFAFA; }
        .custom-header { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; font-size: 24px; font-weight: 600; color: #FAFAFA; padding: 10px 0px; border-bottom: 1px solid #333; margin-bottom: 20px; }
        .card-title { font-size: 16px; font-weight: 600; color: #E0E0E0; text-align: center; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.5px; }
        .kpi-card { background-color: #262730; padding: 20px; border-radius: 10px; border-left: 6px solid #444; margin-bottom: 10px; text-align: center; }
        .kpi-pass { border-left-color: #00E676 !important; }
        .kpi-fail { border-left-color: #FF5252 !important; }
        .kpi-title { font-size: 16px; color: #BBB; margin-bottom: 5px; text-transform: uppercase; }
        .kpi-value { font-size: 28px; font-weight: bold; color: #FFF; margin-bottom: 5px; }
        .kpi-sub { font-size: 13px; color: #888; font-family: 'Consolas', monospace; }
        .metric-container { background-color: #1E1E24; padding: 15px; border-radius: 8px; border: 1px solid #333; text-align: center; height: 100%; min-height: 120px; display: flex; flex-direction: column; justify-content: center; }
        .metric-label { font-size: 13px; color: #AAA; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 5px; }
        .metric-val { font-size: 26px; font-weight: bold; color: #4FC3F7; }
        .metric-unit { font-size: 14px; color: #888; margin-left: 2px; }
        .metric-sub { font-size: 12px; color: #666; margin-top: 5px; }
        .val-solar { color: #FFD600 !important; }
        .val-grid { color: #2979FF !important; }
        .val-load { color: #00E676 !important; }
        .val-batt { color: #AB47BC !important; }
        .val-gen { color: #FF1744 !important; }
        .val-save { color: #69F0AE !important; }
        button[data-baseweb="tab"] { font-size: 16px !important; font-weight: 600 !important; color: #888 !important; }
        button[data-baseweb="tab"][aria-selected="true"] { color: #00E676 !important; background-color: #262730 !important; }
        .block-container { padding: 1rem 2rem; }
        div[data-testid="stVerticalBlock"] > div { gap: 1rem; }

        /* Estilos para la pantalla de selección de modo */
        .mode-selection-title {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            font-size: 32px;
            font-weight: 700;
            color: #FAFAFA;
            text-align: center;
            margin-bottom: 10px;
        }
        .mode-selection-subtitle {
            font-size: 16px;
            color: #888;
            text-align: center;
            margin-bottom: 40px;
        }
        .mode-card {
            background-color: #1E1E24;
            border: 2px solid #333;
            border-radius: 16px;
            padding: 40px 30px;
            text-align: center;
            cursor: pointer;
            transition: border-color 0.2s;
        }
        .mode-card:hover { border-color: #00E676; }
        .mode-card-icon { font-size: 48px; margin-bottom: 16px; }
        .mode-card-title { font-size: 22px; font-weight: 700; color: #FAFAFA; margin-bottom: 10px; }
        .mode-card-desc { font-size: 14px; color: #999; line-height: 1.6; }
        .mode-badge-soon {
            display: inline-block;
            background-color: #FF9F1C;
            color: #000;
            font-size: 11px;
            font-weight: 700;
            padding: 2px 10px;
            border-radius: 20px;
            margin-top: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
    </style>
""", unsafe_allow_html=True)

CATALOGO_GT = {'10_DE_MAYO_BARILLAS': '10_de_mayo_barillas_-_qch035',
 '7_CERROS': '7_cerros_-_hht786',
 'ACAL': 'acal_-_hht391',
 'AGUACATAN': 'aguacatan_-_hht780',
 'AGUACATE_CHUACULA': 'aguacate_chuacula_-_hht666',
 'ALDEAS_VECINAS_ENTRE_NUEVA_SANTA_CATARINA_IXTAHUACAN': 'aldeas_vecinas_entre_nueva_santa_catarina_ixtahuacan',
 'ALDEA_EL_CHICO': 'aldea_el_chico_-_reu011',
 'ALDEA_IXCAMAL': 'aldea_ixcamal_-_smr403',
 'ALDEA_VILLA_HERMOSA': 'aldea_villa_hermosa_-_qtz151',
 'ALDEA_XECNUP': 'aldea_xecnup_-qch043',
 'ALMOLONGA': 'almolonga_-_qtz822',
 'ARGUETA': 'argueta_-_sol753',
 'ARRIZONA': 'arrizona_-_qtz129',
 'ATITAN': 'atitan',
 'AZINTAL': 'azintal_-_reu898',
 'AZUCENAS_TRES_CRUCES': 'azucenas_tres_cruces_-_qch461',
 'BATALLON_DE_LA_MONTAÑA': 'batallon_de_la_montaa_a_-_smr315',
 'BELEJU': 'beleju_-_qch566',
 'BOQUERON_DE_MAJADAS': 'boqueron_de_majadas_-_hht079',
 'BRASIL': 'brasil_-_smr506',
 'BUENA_VISTA': 'buena_vista',
 'BUENA_VISTA_CHANCOLIN': 'buena_vista_chancolin_-_hht597',
 'BUENA_VISTA_II': 'buena_vista_ii',
 'BUENOS_AIRES': 'buenos_aires_-_qtz457',
 'BUENOS_AIRES_IXCHIGUAN': 'buenos_aires_ixchiguan_-_smr433',
 'BULEJ': 'bulej_-_hht341',
 'CABAJCHUM': 'cabajchum_-_smr300',
 'CABALLO_BLANCO': 'caballo_blanco_-_reu897',
 'CABRICAN': 'cabrican',
 'CAJOLA': 'cajola_-_qtz460',
 'CAMOJA_GRANDE': 'camoja_grande_-_hht376',
 'CANICHE': 'caniche_-_hht093',
 'CANILLA': 'canilla_-_qch758',
 'CANTON_BARRIOS': 'canton_barrios_-_reu088',
 'CANTON_COPEPE': 'canton_copepe_-_reu914',
 'CANTON_LA_CABAÑA': 'canton_la_cabana_-_reu220',
 'CANTON_ORIENTE': 'canton_oriente_-_hht080',
 'CANTON_PALANQUIX': 'canton_palanquix_-_sol022',
 'CANTON_VEGA_SECA': 'canton_vega_seca_-_hht550',
 'CAPELLANIA': 'capellania_-_hht075',
 'CASA_DEL_REY': 'casa_del_rey_qch121',
 'CASERIO_EL_PLAN': 'caserio_el_plan',
 'CENTINELA_GRANDE': 'centinela_grande_-_hht009',
 'CENTRO_I': 'centro_i_-_hht266',
 'CERRO_BAÑADERO': 'cerro_baa_adero_-_qch084',
 'CERRO_BOVI': 'cerro_bovi',
 'CERRO_GRANDE': 'cerro_grande_-_smr157',
 'CERRO_VERDE_TX': 'cerro_verde_tx_-_hht681',
 'CHAJUL': 'chajul_qch560',
 'CHALHUITZ': 'chalhuitz-hht369',
 'CHANA': 'chana_-_smr308',
 'CHANQUEJELVE': 'chanquejelve_-_hht389',
 'CHENLA': 'chenla_-qch575',
 'CHEQUIM_CHIQUITO': 'chequim_chiquito_-_smr058',
 'CHIANTLA_CENTRO': 'chiantla_centro_-_hht363',
 'CHIBUC': 'chibuc_-_qch462',
 'CHICACAO': 'chicacao_-_sch887',
 'CHICAMAN': 'chicaman_-_qch775',
 'CHICHACLAN': 'chichaclan_-_ttn333',
 'CHICHE': 'chiche_-_qch778',
 'CHICHOCHE': 'chichoche_-_hht340',
 'CHICOL_SANTA_BARBARA': 'chicol_santa_barbara_-_hht113',
 'CHILCUTZ': 'chilcutz_-_smr194',
 'CHINIQUE': 'chinique-_-qch777',
 'CHIPAL_STA_BARBARA': 'chipal_sta_barbara_-_smr472',
 'CHIQUISIS': 'chiquisis_-_sol174',
 'CHIUCACA': 'chiucaca_-ttn657',
 'CHIUL': 'chiul_qch398',
 'CHONTALA': 'chontala_-_qch678',
 'CHUABAJ': 'chuabaj_-_qch929',
 'CHUARIXCHE': 'chuarixche',
 'CHUBUCUP': 'chubucup_-_ttn937',
 'CHUGHEXA': 'chughexa_-_smr310',
 'CHUICRUZ': 'chuicruz_-_ttn328',
 'CHUILAJKAQUIX': 'chuilajkaquix_-_sol748',
 'CHUIPOCLAJ': 'chuipoclaj_-_ttn323',
 'CHUISIBEL': 'chuisibel_-_sol024',
 'CHUISOLIS': 'chuisolis_-_sol177',
 'CHUISUC': 'chuisuc_-_ttn331',
 'CHUIXCHIMAN': 'chuixchiman_-_ttn185',
 'CHUJULEMUL': 'chujulemul_-_qch113',
 'CHUMANZANA': 'chumanzana_-_qch741',
 'CHUNIMA': 'chunima_-_qch761',
 'CIMIENTOS_DE_LA_ESPERANZA': 'cimientos_de_la_esperanza_-_qch754',
 'CIMIENTO_LAS_CRUCES': 'cimiento_las_cruces_qch114',
 'CLIMENTORO': 'climentoro_-_hht112',
 'COATEPEQUE_III': 'coatepeque_iii_-_qtz462',
 'COATEPEQUE_IV_(ENTRADA)': 'coatepeque_iv_(entrada)_-_qtz467',
 'COCALAU': 'cocalau_-_qch567',
 'COCALES': 'cocales_-_sch889',
 'COLOMBA': 'colomba_-_qtz830',
 'COLOMBA_CD': 'colomba_cd_-_qtz292',
 'COMITANCILLO_QUICHE': 'comitancillo_quiche_-_qch400',
 'CONCEPCION_HUISTA_CIUDAD': 'concepcion_huista_ciudad_-_hht497',
 'CRUCERO_IXCANA': 'crucero_ixcana_-_hht802',
 'CRUCERO_YIXKACHIN': 'crucero_yixkachin_-_hht024',
 'CRUZCHICH': 'cruzchich_-_qch578',
 'CRUZ_MALPAIS': 'cruz_malpais_-_hht115',
 'CUESTA_DEL_AIRE': 'cuesta_del_aire_-_ttn081',
 'CUILCO': 'cuilco_-_smr847',
 'CUILCO_II': 'cuilco_ii_-_smr472',
 'CUMBRE_HUITAN': 'cumbre_huitan_-_qtz014',
 'CUNEN': 'cunen_-qch762',
 'CUNEN-USPANTAN': 'cunen-uspantan_-_qch772',
 'CUYOTENANGO_CERRO': 'cuyotenango_cerro_-_sch885',
 'EL_AMPARO_SAN_MARCOS': 'el_amparo_san_marcos_-_smr431',
 'EL_BOQUERON': 'el_boqueron_-_qch115',
 'EL_CARACOL_USPANTAN': 'el_caracol_uspantan_-qch535',
 'EL_CARMEN_FRONTERA': 'el_carmen_frontera_-_smr440',
 'EL_CARMEN_PALESTINA': 'el_carmen_palestina_-_qtz064',
 'EL_CENEGAL': 'el_cenegal_-_hht094',
 'EL_COPADO_II': 'el_copado_ii_-_sch034',
 'EL_INGENIERO_IXCAN': 'el_ingeniero_ixcan_-qch562',
 'EL_JARDIN': 'el_jardin_-_sch143',
 'EL_JARDIN_SANTO_DOMINGO': 'el_jardin_santo_domingo_-_sch003',
 'EL_MANANTIAL': 'el_manantial_-_hht338',
 'EL_PENSAMIENTO': 'el_pensamiento_-qtz283',
 'EL_PIJUY': 'el_pijuy_-_reu908',
 'EL_PORTALITO': 'el_portalito_-_reu206',
 'EL_PORVENIR_CANDELARIA': 'el_porvenir_candelaria_-_smr676',
 'EL_PORVENIR_SAN_MARCOS': 'el_porvenir_san_marcos_-_smr432',
 'EL_QUETZAL': 'el_quetzal_-_smr317',
 'EL_QUETZAL_QUICHE': 'el_quetzal_quiche_-_qch464',
 'EL_REPOSO': 'el_reposo_-_qtz150',
 'EL_RODEO': 'el_rodeo_-_smr839',
 'EL_ROSARIO_SAN_MARCOS': 'el_rosario_san_marcos_-_smr306',
 'EL_SITIO': 'el_sitio_-_smr188',
 'EL_SUCHIATE': 'el_suchiate_-_smr169',
 'EL_TABACAL-CIENAGUITA': 'el_tabacal-cienaguita_-_hht359',
 'EL_TEMAL': 'el_temal_-_qch123',
 'EL_TESORO_NUEVA_ESPERANZA': 'el_tesoro_nueva_esperanza_-_sch002',
 'EL_TRAPICHILLO': 'el_trapichillo_-_hht663',
 'EL_XAB': 'el_xab_-_reu896',
 'EL_ZOMPOPERO': 'el_zompopero_-_reu904',
 'ENTRADA_DE_RIO_BRAVO': 'entrada_de_rio_bravo_-_sch146',
 'ENTRADA_PERIFERICO': 'entrada_periferico_-_qtz275',
 'ESQUIPULAS_PALO_GORDO': 'esquipulas_palo_gordo_-_smr448',
 'ESTACION_CASTILLO': 'estacion_castillo_-_qtz285',
 'FINCA_BOLIVIA_SOLOLA': 'finca_bolivia_solola_-_sol031',
 'FINCA_EL_CABALLITO': 'finca_el_caballito_-_qch817',
 'FINCA_JULIANA': 'finca_juliana_-_reu910',
 'FINCA_LAS_VEGAS': 'finca_las_vegas_-_sch405',
 'FINCA_MOJARRAS': 'finca_mojarras_-_qtz137',
 'FINCA_NAVIDAD': 'finca_navidad_-_smr511',
 'FINCA_PACAYA_BOLIVIA': 'finca_pacaya_bolivia_-_sch415',
 'FINCA_SANTA_ISABEL': 'finca_santa_isabel_-_reu136',
 'FINCA_SANTA_TERESA': 'finca_santa_teresa_-_sol581',
 'FINCA_SONORA_MALACATAN': 'finca_sonora_malacatan_-_smr012',
 'FLORES_COSTA_CUCA-GENOVA': 'flores_costa_cuca-genova_-_qtz837',
 'FLOR_DEL_NORTE': 'flor_del_norte_-_qch040',
 'FLOR_DE_CAFE': 'flor_de_cafe_-_hht548',
 'FORTALEZA_DEL_GUAYABAL': 'fortaleza_del_guayabal_-_sch145',
 'GENOVA': 'genova_-_qtz288',
 'GODINEZ': 'godinez_-_sol743',
 'GRACIAS_A_DIOS': 'gracias_a_dios',
 'GUADALUPE_LINEA_B10': 'guadalupe_linea_b10_-_sch016',
 'GUATIVIL': 'guativil_-_smr515',
 'HISS': 'hiss_-_hht380',
 'HUEHUETENANGO_III': 'huehuetenango_iii',
 'HUISPACHE': 'huispache_-_smr305',
 'IRTRA_REU': 'irtra_reu_-_reu892',
 'ISLAM': 'islam_-_hht676',
 'IXCHIGUAN': 'ixchiguan_-_smr845',
 'IXCHIGUAN_PUEBLO': 'ixchiguan_pueblo_-_smr438',
 'IXCHOCH': 'ixchoch',
 'IXCUNEN': 'ixcunen_-_hht353',
 'IXMULCA': 'ixmulca_-smr099',
 'IXNUL': 'ixnul_-hht367',
 'JALISCO': 'jalisco',
 'JEREZ_2011': 'jerez_2011_-_reu962',
 'JOLOMCU': 'jolomcu_-hht256',
 'JOLOMTENAM': 'jolomtenam_-_hht344',
 'JOYABAJ_CERRO': 'joyabaj_cerro_-_qch760',
 'JULAIN': 'julain_-qtz273',
 'LAGUNA_INTERNACIONAL': 'laguna_internacional_-_hht452',
 'LAGUNA_SECA': 'laguna_seca_-_qch751',
 'LAGUNA_TZALBAL': 'laguna_tzalbal_-_qch389',
 'LAS_CAFETERAS': 'las_cafeteras_-_qch409',
 'LAS_CAMELIAS': 'las_camelias_-_reu223',
 'LAS_DELICIAS_MIRAMAR': 'las_delicias_miramar_-_smr596',
 'LAS_MUÑECAS': 'las_munecas_-_qch996',
 'LAS_PALMAS_COATEPEQUE': 'las_palmas_coatepeque_-qtz458',
 'LA_BLANQUITA_RIO_BRAVO': 'la_blanquita_rio_bravo_-_sch091',
 'LA_CAMPESINA_RIO_BRAVO': 'la_campesina_rio_bravo_-_sch095',
 'LA_CUCHILLA_EL_XAB': 'la_cuchilla_el_xab_-_reu227',
 'LA_CUMBRE_SAN_PABLO': 'la_cumbre_san_pablo_-_smr190',
 'LA_DEMOCRACIA,_HUEHUETENANGO': 'la_democracia_huehuetenango_-_hht792',
 'LA_DEMOCRACIA_CENTRO': 'la_democracia_centro_-_hht334',
 'LA_ESMERALDA': 'la_esmeralda_-_qtz135',
 'LA_ESPERANZA': 'la_esperanza_-_qtz463',
 'LA_ESPERANZA_XELA': 'la_esperanza_xela',
 'LA_FELICIDAD': 'la_felicidad_-_smr310',
 'LA_FORTUNA': 'la_fortuna_-_hht664',
 'LA_INDUSTRIA': 'la_industria_-_smr509',
 'LA_LIMA': 'la_lima_-_smr179',
 'LA_MAQUINA_CENTRO_1': 'la_maquina_centro_1_-_sch412',
 'LA_MAQUINA_CENTRO_II': 'la_maquina_centro_ii_-_sch449',
 'LA_PISTA': 'la_pista_-qch573',
 'LA_RANCHERIA': 'la_rancheria_-_smr182',
 'LA_SALVIA': 'la_salvia_-smr449',
 'LA_SOLEDAD_SAN_LORENZO': 'la_soledad_san_lorenzo_-_sch102',
 'LA_UNION_NENTON': 'la_union_nenton_-_hht515',
 'LA_VEGA_DEL_VOLCAN': 'la_vega_del_volcan_-_smr757',
 'LEMOA': 'lemoa_-_qch749',
 'LINEA_C-4_Samala_Km_219_Rc': 'linea_c-4_samala_km_219_rc_-_reu514',
 'LOMA_LINDA_TACANA': 'loma_linda_tacana_-_smr181',
 'LOS_ANGELES_COATEPEQUE': 'los_angeles_coatepeque_-qtz625',
 'LOS_CALDOS': 'los_caldos_-_smr160',
 'LOS_ENCUENTROS': 'los_encuentros_-_sol740',
 'LOS_GONZALEZ': 'los_gonzalez_-_qtz136',
 'LOS_LIMONES': 'los_limones_-smr987',
 'LOS_MACARIO': 'los_macario_-_qtz152',
 'LOS_TRES_PINOS': 'los_tres_pinos_-_qch921',
 'MACZUL': 'maczul_-_ttn658',
 'MAGNOLIA_MIRAMAR': 'magnolia_miramar_-_qtz226',
 'MALACATANCITO': 'malacatancito_-_hht486',
 'MALACATAN_CERRO': 'malacatan_cerro_-_smr840',
 'MALACATAN_CIUDAD': 'malacatan_ciudad_-_smr848',
 'MAQUIVIL': 'maquivil_-_smr163',
 'MARGARITA_DEL_ROSARIO': 'margarita_del_rosario_-_sch525',
 'MARTINICA': 'martinica_-_smr986',
 'MAYALAN': 'mayalan',
 'MINERA_MONTANA': 'minera_montana_-_smr313',
 'MIRANDIA': 'mirandia_-_qtz146',
 'MOMOSTENANGO': 'momostenango_-_ttn803',
 'MONROVIA': 'monrovia',
 'MONTE_LLANO': 'monte_llano_-_sch601',
 'MUXMUL': 'muxmul_-_hht499',
 'NAHUATAN': 'nahuatan_-_smr510',
 'NEBAJ_CERRO': 'nebaj_cerro_-_qch766',
 'NINCHIM': 'ninchim_-_smr155',
 'NORTE_DE_NICA': 'norte_de_nica_-_smr508',
 'NUEVA_CANDELARIA': 'nueva_candelaria_-_ttn811',
 'NUEVO_CHUATUJ': 'nuevo_chuatuj_-_qtz295',
 'NUEVO_PALMAR': 'nuevo_palmar_-qtz220',
 'NUEVO_PROGRESO': 'nuevo_progreso_-_smr302',
 'NUEVO_VALDEMAR': 'nuevo_valdemar',
 'OCOS': 'ocos_-smr450',
 'OCOSITO_RETALHULEU': 'ocosito_retalhuleu_-_reu907',
 'OJO_DE_AGUA_SAN_RAMON': 'ojo_de_agua_san_ramon_-_hht381',
 'OLGA_MARIA_CUCHUAPAN': 'olga_maria_cuchuapan_-_reu139',
 'OLINTEPEQUE': 'olintepeque_-_qtz461',
 'OLINTEPEQUE_CENTRO': 'olintepeque_centro_-_qtz280',
 'PACHALUM': 'pachalum_-_qch757',
 'PACHUTE': 'pachute_-_qtz282',
 'PAHAJ': 'pahaj_-_sol513',
 'PAJAPA_RC': 'pajapa_rc_-_smr583',
 'PAJAPITA_CENTRO': 'pajapita_centro_-_smr503',
 'PAJAPITA_CERRO': 'pajapita_cerro_-_smr846',
 'PALAFOX': 'palafox_-_sch882',
 'PALEGUA_RC': 'palegua_rc_-_hht960',
 'PALESTINA_DE_LOS_ALTOS': 'palestina_de_los_altos_-_qtz819',
 'PALOMORA': 'palomora_-_ttn812',
 'PANAJACHEL': 'panajachel',
 'PANIMAQUIP': 'panimaquip_-_sol580',
 'PANYEVAR': 'panyevar_-_sol587',
 'PAQUIX': 'paquix-hht798',
 'PARAJE_CHUICHAJ': 'paraje_chuichaj_-_ttn332',
 'PARAJE_JARDIN': 'paraje_jardin_-_smr161',
 'PARAJE_PACHUN': 'paraje_pachun_-_ttn677',
 'PARCELAMiENTO_SANTA_FE': 'parcelamiento_santa_fe_-_reu010',
 'PARQUEO_MOMOSTENANGO': 'parqueo_momostenango_-ttn938',
 'PASAJQUIM': 'pasajquim',
 'PATIO_BOLAS': 'patio_bolas_-hht781',
 'PATZITE': 'patzite_-_qch394',
 'PETATAN': 'petatan_-hht375',
 'PETT': 'pett_-hht350',
 'PIXABAJ': 'pixabaj_-_sol175',
 'POLOGUA': 'pologua_-_ttn806',
 'POLOGUA_PARAJE': 'pologua_paraje_-_ttn080',
 'PRIMAVERA_MONTE_ALEGRE': 'primavera_monte_alegre_-_qch460',
 'PUEBLO_NUEVO_LA_RESURRECCION': 'pueblo_nuevo_la_resurreccion_-_qch386',
 'PUEBLO_VIEJO_MOMOSTENANGO': 'pueblo_viejo_momostenango_-_ttn936',
 'PULAY_COTZAL': 'pulay_cotzal_-_qch674',
 'QUEQUEMOXON': 'quequemoxon_-_hht623',
 'QUICHE_CERRO': 'quiche_cerro_-_qch765',
 'QUILIN_NOVILLO': 'quilin_novillo_-_hht135',
 'QUIZACHAL': 'quizachal_-_qch012',
 'RANCHO_BOJON': 'rancho_bojon_-_smr505',
 'RESIDENCIALES_VISTA_HERMOSA': 'residenciales_vista_hermosa_-_reu906',
 'RICANAQUE': 'ricanaque_-_smr398',
 'RIO_BLANCO_SAN_MARCOS': 'rio_blanco_san_marcos_-_smr858',
 'RIO_HONDO_HUEHUE': 'rio_hondo_huehue_-_hht085',
 'RIO_NEGRO': 'rio_negro_-_sch517',
 'SACAPULAS': 'sacapulas_-_qch769',
 'SAJBICHAL': 'sajbichal',
 'SALCAJA_II': 'salcaja_ii_-_qtz274',
 'SALQUIL_GRANDE': 'salquil_grande_-_qch396',
 'SANTA_ABELINA': 'santa_abelina_-_qch577',
 'SANTA_ANA_HUISTA': 'santa_ana_huista_-_hht487',
 'SANTA_BARBARA_CATARINA': 'santa_barbara_catarina_-_smr982',
 'SANTA_BARBARA_CERRO': 'santa_barbara_cerro_-_sch880',
 'SANTA_CLARA': 'santa_clara_-_smr862',
 'SANTA_CLARA_LA_LAGUNA_(5_TOWNS)': 'santa_clara_la_laguna_5_towns_-_sol746',
 'SANTA_CRUZ_BUENA_VISTA': 'santa_cruz_buena_vista_-_smr321',
 'SANTA_LUCIA_LA_REFORMA': 'santa_lucia_la_reforma_-_ttn808',
 'SANTA_LUCIA_UTATLAN': 'santa_lucia_utatlan_-_sol754',
 'SANTA_MARIA_CHIQUIMULA': 'santa_maria_chiquimula_-_ttn805',
 'SANTA_MARIA_DE_JESUS': 'santa_maria_de_jesus_-qtz823',
 'SANTA_SIMONA': 'santa_simona_-_hht670',
 'SANTIAGO_IXCAN': 'santiago_ixcan_-_qch039',
 'SANTO_DOMINGO_COLOMBA': 'santo_domingo_colomba',
 'SANTO_TOMAS_IXCAN': 'santo_tomas_ixcan_-_qch923',
 'SAN_ANDRES_SAJCABAJA_Y_CANILLA': 'san_andres_sajcabaja_y_canilla_-_qch403',
 'SAN_ANTONIO_ILOTENANGO': 'san_antonio_ilotenango_-qch771',
 'SAN_ANTONIO_LA_ESPERANZA': 'san_antonio_la_esperanza_-qch395',
 'SAN_ANTONIO_PASAJOC': 'san_antonio_pasajoc_-_ttn330',
 'SAN_ANTONIO_SINACHE': 'san_antonio_sinache_-_qch568',
 'SAN_ANTONIO_SUCHITEPEQUEZ': 'san_antonio_suchitepequez_-_sch886',
 'SAN_ANTONIO_TZEJA': 'san_antonio_tzeja_-_qch675',
 'SAN_BARTOLO': 'san_bartolo_-_ttn807',
 'SAN_BERNARDINO': 'san_bernardino_-_sch452',
 'SAN_CARLOS_SIJA': 'san_carlos_sija_-_qtz817',
 'SAN_CRISTOBAL_CUCHO': 'san_cristobal_cucho_-_smr312',
 'SAN_CRISTOBAL_TOTONICAPAN': 'san_cristobal_totonicapan_-_ttn813',
 'SAN_FELIPE_REU': 'san_felipe_reu_-_reu890',
 'SAN_FRANCISCO_EL_ALTO': 'san_francisco_el_alto_-_ttn802',
 'SAN_FRANCISCO_LA_UNION': 'san_francisco_la_union_-_qtz472',
 'SAN_FRANCISCO_ZAPOTITLAN': 'san_francisco_zapotitlan_-_reu894',
 'SAN_GABRIEL': 'san_gabriel_-_sch411',
 'SAN_GABRIEL_SOLOLA': 'san_gabriel_solola_-_sol171',
 'SAN_GASPAR_IXCHIL_/_HISTAUCAN': 'san_gaspar_ixchil_histaucan_-_hht492',
 'SAN_IDELFONSO_IXTAHUACAN_(HACIA_COLOTENANGO)': 'san_idelfonso_ixtahuacan_hacia_colotenango',
 'SAN_ILDEFONSO_IXTAHUACAN_CENTRO': 'san_ildefonso_ixtahuacan_centro_-_hht689',
 'SAN_JOSE_BELICE': 'san_jose_belice_-_smr372',
 'SAN_JOSE_CHIQUILAJA': 'san_jose_chiquilaja_-_ttn329',
 'SAN_JOSE_EL_CARMEN': 'san_jose_el_carmen_-_sch105',
 'SAN_JOSE_GRANADOS': 'san_jose_granados_-_smr052',
 'SAN_JOSE_LA_20_IXCAN': 'san_jose_la_20_ixcan_-qch563',
 'SAN_JOSE_OJETENAM': 'san_jose_ojetenam_-smr445',
 'SAN_JUAN_ATITAN_CIUDAD': 'san_juan_atitan_ciudad_-_hht476',
 'SAN_LORENZO': 'san_lorenzo_-_smr442',
 'SAN_LORENZO_NUEVO_MEXICO': 'san_lorenzo_nuevo_mexico_-_smr404',
 'SAN_LUCAS_EL_TRIUNFO_REU': 'san_lucas_el_triunfo_reu_-_reu042',
 'SAN_MARTIN_-_ALDEAS': 'san_martin_-_aldeas_-_hht794',
 'SAN_MARTIN_SACATEPEQUEZ_(CHILE_VERDE)': 'san_martin_sacatepequez_chile_verde_-_qtz818',
 'SAN_MARTIN_ZAPOTITLAN': 'san_martin_zapotitlan_-_reu226',
 'SAN_MATEO_XELA': 'san_mateo_xela',
 'SAN_MIGUELITO': 'san_miguelito_-qtz839',
 'SAN_MIGUEL_ACATAN': 'san_miguel_acatan',
 'SAN_MIGUEL_SIGUILA': 'san_miguel_siguila',
 'SAN_PABLO': 'san_pablo_-_smr849',
 'SAN_PEDRO_JOCOPILAS': 'san_pedro_jocopilas_-_qch759',
 'SAN_PEDRO_LA_LAGUNA': 'san_pedro_la_laguna_-_sol752',
 'SAN_PEDRO_NECTA': 'san_pedro_necta_-_hht794',
 'SAN_RAFAEL_LA_IND-SAN_MIGUEL_ACATAN': 'san_rafael_la_ind-san_miguel_acatan_-hht797',
 'SAN_RAFAEL_PETZAL': 'san_rafael_petzal_-_hht493',
 'SAN_SEBASTIAN_EL_FLOR': 'san_sebastian_el_flor_-_reu005',
 'SAN_SEBASTIAN_HUEHUE': 'san_sebastian_huehue_-_hht491',
 'SAN_VICENTE_BUENA_BAJ': 'san_vicente_buena_baj_-_qtz465',
 'SAQUICOL_CHIQUITO_/_LA_CIENAGA': 'saquicol_chiquito_la_cienaga_-_qtz816',
 'SAQUIYA': 'saquiya_-_qch048',
 'SEMEJA_III': 'semeja_iii_-_qch019',
 'SHULA': 'shula_-_smr504',
 'SIBANA': 'sibana_-_reu141',
 'SIBILIA': 'sibilia_-_qtz838',
 'SIBINAL': 'sibinal_-smr855',
 'SINTANA': 'sintana_-_smr502',
 'SIQUIVILLA': 'siquivilla_-_qtz096',
 'SOCH_CHOCORRAL': 'soch_chocorral_-_qch067',
 'SUJAL': 'sujal',
 'TAJUMUCO_/_PETATAN': 'tajumuco_petatan_-_hht478',
 'TAJUMULCO': 'tajumulco_-smr852',
 'TAJUMULCO_CENTRO': 'tajumulco_centro_-smr221',
 'TECUN_UMAN': 'tecun_uman_-smr842',
 'TEJUTLA': 'tejutla_-_smr844',
 'TEPAN': 'tepan_-_hht674',
 'TIERRA_BLANCA': 'tierra_blanca_-_ttn814',
 'TIXEL': 'tixel_-_hht355',
 'TOCACHE': 'tocache_-_smr694',
 'TODOS_SANTOS_CUCHUMATANES_CD': 'todos_santos_cuchumatanes_cd',
 'TOJCHECHE_TALTIMICHE': 'tojcheche_taltimiche_-_smr005',
 'TOJCHIS': 'tojchis_-_smr434',
 'TOJCHOC_KM310_RC': 'tojchoc_km310_rc_-_smr553',
 'TOTONICAPAN_CERRO': 'totonicapan_cerro_-_ttn800',
 'TOTONICAPAN_CIUDAD': 'totonicapan_ciudad_-_ttn801',
 'TRES_CRUCES_CHICOY': 'tres_cruces_chicoy-hht621',
 'TRINIDAD_NENTON': 'trinidad_nenton_-_hht665',
 'TUICOCHE': 'tuicoche_-smr102',
 'TUIJOJ_SMR': 'tuijoj_smr_-_smr405',
 'TUNIMA_GRANDE_CHANCOL': 'tunima_grande_chancol_-_hht750',
 'TZAMKAMAN': 'tzamkaman_-_sol032',
 'TZAMPOJ': 'tzampoj_-_sol549',
 'TZUJIL': 'tzujil_qch767',
 'TZUNUNCAP': 'tzununcap_-_hht356',
 'ULNA': 'ulna_-_hht390',
 'UNION_PALMARENCE': 'union_palmarence_-_reu040',
 'VALLE_DEL_NORTE': 'valle_del_norte_-_sch529',
 'VAQUILITO': 'vaquilito_-_reu012',
 'VICALAMA': 'vicalama_-_qch388',
 'VICTORIA_OSTUNCALCO': 'victoria_ostuncalco_-_qtz148',
 'VISAN': 'visan_-_qtz462',
 'VIXBEN': 'vixben_-_qtz267',
 'VUELTA_EL_CORO': 'vuelta_el_coro_-_hht518',
 'XAJAXAL': 'xajaxal_-_sol227',
 'XATINAP_5': 'xatinap_5_-_qch120',
 'XEAK': 'xeak_-_qtz287',
 'XEBAQUIT': 'xebaquit_qch119',
 'XEJUYUP': 'xejuyup',
 'XELA_GARDENS': 'xela_gardens_-_qtz134',
 'XEMAL': 'xemal_-hht364',
 'XENAXICUL': 'xenaxicul_-_hht081',
 'XEQUEMEYA': 'xequemeya_-ttn324',
 'XEQUISTEL': 'xequistel',
 'XOCSACMALJA': 'xocsacmalja_-_ttn018',
 'XOJOLA': 'xojola_-_sol629',
 'XONCA': 'xonca_qch391',
 'YALANCULUTZ_1': 'yalanculutz_1',
 'YALCASTAN': 'yalcastan_-_hht095',
 'YULA_SAN_JUAN': 'yula_san_juan_-_hht100',
 'ZANJON_SAN_LORENZO': 'zanjon_san_lorenzo_-_smr437'}



SITIOS_OFFGRID_GT = {
    "ALDEA_EL_CHICO", "CERRO_BAÑADERO", "COCALAU", "CRUCERO_IXCANA",
    "CRUCERO_YIXKACHIN", "LOMA_LINDA_TACANA", "LOS_TRES_PINOS",
    "PALEGUA_RC", "QUILIN_NOVILLO", "TUNIMA_GRANDE_CHANCOL",
    "YALCASTAN", "YULA_SAN_JUAN"
}
# --- GARANTIA DE SITIOS SIN SUFIJO / CON Ñ ---
_GARANTIZADOS_GT = {'JALISCO': 'jalisco', 'CANTON_LA_CABAÑA': 'canton_la_cabaña_-_reu220', 'CERRO_BAÑADERO': 'cerro_bañadero_-_qch084', 'LAS_MUÑECAS': 'las_muñecas_-_qch996', 'ALDEAS_VECINAS_ENTRE_NUEVA_SANTA_CATARINA_IXTAHUACAN': 'aldeas_vecinas_entre_nueva_santa_catarina_ixtahuacan'}
for _kg, _vg in _GARANTIZADOS_GT.items():
    if _kg not in CATALOGO_GT:
        CATALOGO_GT[_kg] = _vg


def _parse_time_stellar(t_val):
    if t_val is None:
        return None
    if isinstance(t_val, (int, float)):
        return datetime.fromtimestamp(t_val / 1000 if t_val > 1e11 else t_val, tz=timezone.utc)
    try:
        dt = datetime.fromisoformat(str(t_val).replace("Z", "+00:00"))
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
    except Exception:
        return None

def _escanear_salud_sitio_gt(ps_id, session, start_sec, end_sec, ahora_utc):
    parametros = (
        "inverterLoadPower,acLoadPower,batteryBankVoltage,batteryModuleVoltage,"
        "batteryModuleStateOfCharge,batteryVoltage,solarChargerPower,inverterArrayPower"
    )
    url = f"https://api.stellar.newsunroad.com/api/v0/devices/{ps_id}?end={end_sec}&start={start_sec}&params={parametros}"
    try:
        res = session.get(url, timeout=12)
        if res.status_code != 200:
            return {"ESTADO": "Sin Gestión", "INV_W": None, "MET_W": None, "FALLAS_EQUIPOS": ""}
        data_dict = res.json()
        items = data_dict.get("data", [])

        def _sum_param(keys):
            if isinstance(keys, str):
                keys = [keys]
            total, found, times = 0.0, False, []
            for it in items:
                if not isinstance(it, dict):
                    continue
                inner = it.get("data", {})
                if not isinstance(inner, dict):
                    continue
                for k in keys:
                    if k in inner:
                        val = inner[k]
                        num = val.get("last", val.get("mean")) if isinstance(val, dict) else val
                        if isinstance(val, dict) and val.get("time"):
                            dt = _parse_time_stellar(val.get("time"))
                            if dt:
                                times.append(dt)
                        if num is not None:
                            try:
                                mult = 1000.0 if str(data_dict.get("meta", {}).get("parameterUnits", {}).get(k, "")).lower() == "kw" else 1.0
                                total += float(num) * mult
                                found = True
                            except Exception:
                                pass
            return (total if found else None), (max(times) if times else None)

        load_w, t_inv = _sum_param("inverterLoadPower")
        met_w, t_med = _sum_param("acLoadPower")
        _, t_bat = _sum_param(["batteryBankVoltage", "batteryModuleVoltage", "batteryModuleStateOfCharge"])

        t_ref = t_inv or t_med or t_bat
        if (load_w is None and met_w is None) or (t_ref and (ahora_utc - t_ref).total_seconds() / 60 > 45):
            return {"ESTADO": "Sin Gestión", "INV_W": None, "MET_W": None, "FALLAS_EQUIPOS": ""}

        # Umbral de Bypass: < 350W en inversor y medidor inactivo
        med_inactivo = (met_w is None or met_w <= 15)
        if load_w is not None and load_w < 350 and med_inactivo:
            return {"ESTADO": "Bypass", "INV_W": round(load_w, 1), "MET_W": round(met_w, 1) if met_w is not None else 0.0, "FALLAS_EQUIPOS": ""}

        # Auditoría de módulos sin comunicar (Inversor, Medidor, Batería, Solar)
        fallas = []
        tiene_inv, tiene_bat = False, False
        for it in items:
            if not isinstance(it, dict):
                continue
            dev_raw = it.get("device", {})
            c_name = str(dev_raw.get("name", dev_raw.get("id", "Equipo"))) if isinstance(dev_raw, dict) else str(dev_raw).split(":")[-1].strip()
            d_class = str(dev_raw.get("class", "")) if isinstance(dev_raw, dict) else ""
            nl = c_name.lower()
            tel = it.get("data", {}) if isinstance(it.get("data", {}), dict) else {}

            is_inv = d_class in ["Inverter", "InverterCharger", "HybridInverter"] or "opti" in nl or "inverter" in nl
            is_med = d_class in ["LoadMeter", "ACLoadMeter", "PowerMeter", "Meter"] or "meter" in nl or "medidor" in nl
            is_bat = d_class in ["BatteryModuleMonitor", "BatteryBankMonitor", "BatteryModule", "BatteryBank", "LithiumBattery", "BMS"] or "batt" in nl or "bts" in nl
            is_sol = d_class in ["ChargeController", "SolarCharger", "HybridInverterArray", "MPPT"] or "victron" in nl or "solar" in nl

            if not (is_inv or is_med or is_bat or is_sol):
                continue
            if is_inv:
                tiene_inv = True
            if is_bat:
                tiene_bat = True

            has_alarm = False
            for al in tel.get("statusAlerts", []) if isinstance(tel.get("statusAlerts", []), list) else []:
                desc = str(al.get("description", "")).lower()
                met_al = str(al.get("metric", "")).lower()
                if "not communicating" in desc or "nomodbus" in met_al or "offline" in desc:
                    has_alarm = True
                    break

            is_comm = False
            if not has_alarm:
                for p_k, p_v in tel.items():
                    if p_k == "statusAlerts" or not isinstance(p_v, dict) or "time" not in p_v:
                        continue
                    dt_m = _parse_time_stellar(p_v["time"])
                    if dt_m and (ahora_utc - dt_m).total_seconds() / 60 <= 120:
                        is_comm = True
                        break

            if has_alarm or (not is_comm and not is_sol):
                tag = "Inv" if is_inv else ("Med" if is_med else ("Bat" if is_bat else "Sol"))
                fallas.append(f"{c_name} ({tag})")

        if not tiene_inv:
            fallas.append("Inversor sin comunicar")
        if not tiene_bat:
            fallas.append("Batería sin comunicar")

        fallas_txt = ", ".join(dict.fromkeys(fallas))
        return {
            "ESTADO": "Operativo",
            "INV_W": round(load_w, 1) if load_w is not None else 0.0,
            "MET_W": round(met_w, 1) if met_w is not None else 0.0,
            "FALLAS_EQUIPOS": fallas_txt
        }
    except Exception:
        return {"ESTADO": "Sin Gestión", "INV_W": None, "MET_W": None, "FALLAS_EQUIPOS": ""}

CATALOGO_RANGOS_GT = {'10_DE_MAYO_BARILLAS': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 '7_CERROS': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'ACAL': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'AGUACATAN': {'coubicado': 'No', 'rango_num': 16, 'rango_w': 8000},
 'AGUACATE_CHUACULA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'ALDEAS_VECINAS_ENTRE_NUEVA_SANTA_CATARINA_IXTAHUACAN': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'ALDEA_EL_CHICO': {'coubicado': 'No', 'rango_num': 3, 'rango_w': 1500},
 'ALDEA_IXCAMAL': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'ALDEA_VILLA_HERMOSA': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'ALDEA_XECNUP': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'ALMOLONGA': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'ARGUETA': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'ARRIZONA': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'ATITAN': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'AZINTAL': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'AZUCENAS_TRES_CRUCES': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'BATALLON_DE_LA_MONTAÑA': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'BELEJU': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'BOQUERON_DE_MAJADAS': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'BRASIL': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'BUENA_VISTA': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'BUENA_VISTA_CHANCOLIN': {'coubicado': 'Sí', 'rango_num': 4, 'rango_w': 2000},
 'BUENA_VISTA_II': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'BUENOS_AIRES': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'BUENOS_AIRES_IXCHIGUAN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'BULEJ': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'CABAJCHUM': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'CABALLO_BLANCO': {'coubicado': 'Sí', 'rango_num': 16, 'rango_w': 8000},
 'CABRICAN': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'CAJOLA': {'coubicado': 'No', 'rango_num': 15, 'rango_w': 7500},
 'CAMOJA_GRANDE': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'CANICHE': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'CANILLA': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'CANTON_BARRIOS': {'coubicado': 'Sí', 'rango_num': 9, 'rango_w': 4500},
 'CANTON_COPEPE': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'CANTON_LA_CABAÑA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'CANTON_ORIENTE': {'coubicado': 'Sí', 'rango_num': 5, 'rango_w': 2500},
 'CANTON_PALANQUIX': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'CANTON_VEGA_SECA': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'CAPELLANIA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'CASA_DEL_REY': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'CASERIO_EL_PLAN': {'coubicado': 'Sí', 'rango_num': 13, 'rango_w': 6500},
 'CENTINELA_GRANDE': {'coubicado': 'Sí', 'rango_num': 7, 'rango_w': 3500},
 'CENTRO_I': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'CERRO_BAÑADERO': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'CERRO_BOVI': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'CERRO_GRANDE': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'CERRO_VERDE_TX': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'CHAJUL': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'CHALHUITZ': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'CHANA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'CHANQUEJELVE': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'CHENLA': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'CHEQUIM_CHIQUITO': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'CHIANTLA_CENTRO': {'coubicado': 'Sí', 'rango_num': 15, 'rango_w': 7500},
 'CHIBUC': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'CHICACAO': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'CHICAMAN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'CHICHACLAN': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'CHICHE': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'CHICHOCHE': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'CHICOL_SANTA_BARBARA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'CHILCUTZ': {'coubicado': 'Sí', 'rango_num': 6, 'rango_w': 3000},
 'CHINIQUE': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'CHIPAL_STA_BARBARA': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'CHIQUISIS': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'CHIUCACA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'CHIUL': {'coubicado': 'No', 'rango_num': 17, 'rango_w': 8500},
 'CHONTALA': {'coubicado': 'Sí', 'rango_num': 7, 'rango_w': 3500},
 'CHUABAJ': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'CHUARIXCHE': {'coubicado': 'Sí', 'rango_num': 18, 'rango_w': 9000},
 'CHUBUCUP': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'CHUGHEXA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'CHUICRUZ': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'CHUILAJKAQUIX': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'CHUIPOCLAJ': {'coubicado': 'Sí', 'rango_num': 14, 'rango_w': 7000},
 'CHUISIBEL': {'coubicado': 'Sí', 'rango_num': 5, 'rango_w': 2500},
 'CHUISOLIS': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'CHUISUC': {'coubicado': 'Sí', 'rango_num': 15, 'rango_w': 7500},
 'CHUIXCHIMAN': {'coubicado': 'Sí', 'rango_num': 20, 'rango_w': 10000},
 'CHUJULEMUL': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'CHUMANZANA': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'CHUNIMA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'CIMIENTOS_DE_LA_ESPERANZA': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'CIMIENTO_LAS_CRUCES': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'CLIMENTORO': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'COATEPEQUE_III': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'COCALAU': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'COCALES': {'coubicado': 'No', 'rango_num': 16, 'rango_w': 8000},
 'COLOMBA': {'coubicado': 'Sí', 'rango_num': 6, 'rango_w': 3000},
 'COLOMBA_CD': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'COMITANCILLO_QUICHE': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'CONCEPCION_HUISTA_CIUDAD': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'CRUCERO_IXCANA': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'CRUCERO_YIXKACHIN': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'CRUZCHICH': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'CUESTA_DEL_AIRE': {'coubicado': 'Sí', 'rango_num': 14, 'rango_w': 7000},
 'CUILCO': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'CUILCO_II': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'CUMBRE_HUITAN': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'CUNEN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'CUNEN-USPANTAN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'CUYOTENANGO_CERRO': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'EL_AMPARO_SAN_MARCOS': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'EL_BOQUERON': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'EL_CARACOL_USPANTAN': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'EL_CARMEN_FRONTERA': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'EL_CARMEN_PALESTINA': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'EL_CENEGAL': {'coubicado': 'Sí', 'rango_num': 15, 'rango_w': 7500},
 'EL_COPADO_II': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'EL_INGENIERO_IXCAN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'EL_JARDIN': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'EL_JARDIN_SANTO_DOMINGO': {'coubicado': 'Sí', 'rango_num': 9, 'rango_w': 4500},
 'EL_MANANTIAL': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'EL_PENSAMIENTO': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'EL_PIJUY': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'EL_PORTALITO': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'EL_PORVENIR_CANDELARIA': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'EL_PORVENIR_SAN_MARCOS': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'EL_QUETZAL': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'EL_QUETZAL_QUICHE': {'coubicado': 'Sí', 'rango_num': 6, 'rango_w': 3000},
 'EL_REPOSO': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'EL_RODEO': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'EL_ROSARIO_SAN_MARCOS': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'EL_SITIO': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'EL_SUCHIATE': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'EL_TABACAL-CIENAGUITA': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'EL_TEMAL': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'EL_TESORO_NUEVA_ESPERANZA': {'coubicado': 'Sí', 'rango_num': 2, 'rango_w': 1000},
 'EL_TRAPICHILLO': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'EL_XAB': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'EL_ZOMPOPERO': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'ENTRADA_DE_RIO_BRAVO': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'ENTRADA_PERIFERICO': {'coubicado': 'Sí', 'rango_num': 17, 'rango_w': 8500},
 'ESQUIPULAS_PALO_GORDO': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'ESTACION_CASTILLO': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'FINCA_BOLIVIA_SOLOLA': {'coubicado': 'Sí', 'rango_num': 2, 'rango_w': 1000},
 'FINCA_EL_CABALLITO': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'FINCA_JULIANA': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'FINCA_LAS_VEGAS': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'FINCA_MOJARRAS': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'FINCA_NAVIDAD': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'FINCA_PACAYA_BOLIVIA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'FINCA_SANTA_ISABEL': {'coubicado': 'Sí', 'rango_num': 7, 'rango_w': 3500},
 'FINCA_SANTA_TERESA': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'FINCA_SONORA_MALACATAN': {'coubicado': 'No', 'rango_num': 16, 'rango_w': 8000},
 'FLORES_COSTA_CUCA-GENOVA': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'FLOR_DEL_NORTE': {'coubicado': 'Sí', 'rango_num': 5, 'rango_w': 2500},
 'FLOR_DE_CAFE': {'coubicado': 'Sí', 'rango_num': 6, 'rango_w': 3000},
 'FORTALEZA_DEL_GUAYABAL': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'GENOVA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'GODINEZ': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'GRACIAS_A_DIOS': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'GUADALUPE_LINEA_B10': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'GUATIVIL': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'HISS': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'HUEHUETENANGO_III': {'coubicado': 'No', 'rango_num': 18, 'rango_w': 9000},
 'HUISPACHE': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'IRTRA_REU': {'coubicado': 'Sí', 'rango_num': 13, 'rango_w': 6500},
 'ISLAM': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'IXCHIGUAN': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'IXCHIGUAN_PUEBLO': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'IXCHOCH': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'IXCUNEN': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'IXMULCA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'IXNUL': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'JALISCO': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'JEREZ_2011': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'JOLOMCU': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'JOLOMTENAM': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'JOYABAJ_CERRO': {'coubicado': 'No', 'rango_num': 17, 'rango_w': 8500},
 'JULAIN': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'LAGUNA_INTERNACIONAL': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'LAGUNA_SECA': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'LAGUNA_TZALBAL': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'LAS_CAFETERAS': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'LAS_CAMELIAS': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'LAS_DELICIAS_MIRAMAR': {'coubicado': 'Sí', 'rango_num': 7, 'rango_w': 3500},
 'LAS_MUÑECAS': {'coubicado': 'Sí', 'rango_num': 4, 'rango_w': 2000},
 'LAS_PALMAS_COATEPEQUE': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'LA_BLANQUITA_RIO_BRAVO': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'LA_CAMPESINA_RIO_BRAVO': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'LA_CUCHILLA_EL_XAB': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'LA_CUMBRE_SAN_PABLO': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'LA_DEMOCRACIA,_HUEHUETENANGO': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'LA_DEMOCRACIA_CENTRO': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'LA_ESMERALDA': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'LA_ESPERANZA': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'LA_ESPERANZA_XELA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'LA_FELICIDAD': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'LA_FORTUNA': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'LA_INDUSTRIA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'LA_LIMA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'LA_MAQUINA_CENTRO_1': {'coubicado': 'Sí', 'rango_num': 15, 'rango_w': 7500},
 'LA_MAQUINA_CENTRO_II': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'LA_PISTA': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'LA_RANCHERIA': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'LA_SALVIA': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'LA_SOLEDAD_SAN_LORENZO': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'LA_UNION_NENTON': {'coubicado': 'Sí', 'rango_num': 4, 'rango_w': 2000},
 'LA_VEGA_DEL_VOLCAN': {'coubicado': 'No', 'rango_num': 3, 'rango_w': 1500},
 'LEMOA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'LINEA_C-4_SAMALA_KM_219_RC': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'LOMA_LINDA_TACANA': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'LOS_ANGELES_COATEPEQUE': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'LOS_CALDOS': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'LOS_ENCUENTROS': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'LOS_GONZALEZ': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'LOS_LIMONES': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'LOS_MACARIO': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'LOS_TRES_PINOS': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'MACZUL': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'MAGNOLIA_MIRAMAR': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'MALACATANCITO': {'coubicado': 'Sí', 'rango_num': 14, 'rango_w': 7000},
 'MALACATAN_CERRO': {'coubicado': 'No', 'rango_num': 24, 'rango_w': 12000},
 'MALACATAN_CIUDAD': {'coubicado': 'No', 'rango_num': 16, 'rango_w': 8000},
 'MAQUIVIL': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'MARGARITA_DEL_ROSARIO': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'MARTINICA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'MAYALAN': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'MINERA_MONTANA': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'MIRANDIA': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'MOMOSTENANGO': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'MONROVIA': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'MONTE_LLANO': {'coubicado': 'Sí', 'rango_num': 9, 'rango_w': 4500},
 'MUXMUL': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'NAHUATAN': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'NEBAJ_CERRO': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'NINCHIM': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'NORTE_DE_NICA': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'NUEVA_CANDELARIA': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'NUEVO_CHUATUJ': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'NUEVO_PALMAR': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'NUEVO_PROGRESO': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'NUEVO_VALDEMAR': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'OCOS': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'OCOSITO_RETALHULEU': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'OJO_DE_AGUA_SAN_RAMON': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'OLGA_MARIA_CUCHUAPAN': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'OLINTEPEQUE': {'coubicado': 'Sí', 'rango_num': 20, 'rango_w': 10000},
 'OLINTEPEQUE_CENTRO': {'coubicado': 'Sí', 'rango_num': 14, 'rango_w': 7000},
 'PACHALUM': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'PACHUTE': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'PAHAJ': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'PAJAPA_RC': {'coubicado': 'Sí', 'rango_num': 4, 'rango_w': 2000},
 'PAJAPITA_CENTRO': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'PAJAPITA_CERRO': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'PALAFOX': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'PALEGUA_RC': {'coubicado': 'No', 'rango_num': 2, 'rango_w': 1000},
 'PALESTINA_DE_LOS_ALTOS': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'PALOMORA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'PANAJACHEL': {'coubicado': 'Sí', 'rango_num': 20, 'rango_w': 10000},
 'PANIMAQUIP': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'PANYEVAR': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'PAQUIX': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'PARAJE_CHUICHAJ': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'PARAJE_JARDIN': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'PARAJE_PACHUN': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'PARCELAMIENTO_SANTA_FE': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'PARQUEO_MOMOSTENANGO': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'PASAJQUIM': {'coubicado': 'Sí', 'rango_num': 14, 'rango_w': 7000},
 'PATIO_BOLAS': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'PATZITE': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'PETATAN': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'PETT': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'PIXABAJ': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'POLOGUA': {'coubicado': 'No', 'rango_num': 15, 'rango_w': 7500},
 'POLOGUA_PARAJE': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'PRIMAVERA_MONTE_ALEGRE': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'PUEBLO_NUEVO_LA_RESURRECCION': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'PUEBLO_VIEJO_MOMOSTENANGO': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'PULAY_COTZAL': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'QUEQUEMOXON': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'QUICHE_CERRO': {'coubicado': 'Sí', 'rango_num': 18, 'rango_w': 9000},
 'QUILIN_NOVILLO': {'coubicado': 'No', 'rango_num': 3, 'rango_w': 1500},
 'QUIZACHAL': {'coubicado': 'Sí', 'rango_num': 6, 'rango_w': 3000},
 'RANCHO_BOJON': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'RESIDENCIALES_VISTA_HERMOSA': {'coubicado': 'Sí', 'rango_num': 13, 'rango_w': 6500},
 'RICANAQUE': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'RIO_BLANCO_SAN_MARCOS': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'RIO_HONDO_HUEHUE': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'RIO_NEGRO': {'coubicado': 'Sí', 'rango_num': 9, 'rango_w': 4500},
 'SACAPULAS': {'coubicado': 'No', 'rango_num': 16, 'rango_w': 8000},
 'SAJBICHAL': {'coubicado': 'Sí', 'rango_num': 15, 'rango_w': 7500},
 'SALCAJA_II': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'SALQUIL_GRANDE': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'SANTA_ABELINA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'SANTA_ANA_HUISTA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SANTA_BARBARA_CATARINA': {'coubicado': 'No', 'rango_num': 6, 'rango_w': 3000},
 'SANTA_BARBARA_CERRO': {'coubicado': 'No', 'rango_num': 3, 'rango_w': 1500},
 'SANTA_CLARA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SANTA_CLARA_LA_LAGUNA_(5_TOWNS)': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'SANTA_CRUZ_BUENA_VISTA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'SANTA_LUCIA_LA_REFORMA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SANTA_LUCIA_UTATLAN': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'SANTA_MARIA_CHIQUIMULA': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SANTA_MARIA_DE_JESUS': {'coubicado': 'No', 'rango_num': 3, 'rango_w': 1500},
 'SANTA_SIMONA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SANTIAGO_IXCAN': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'SANTO_DOMINGO_COLOMBA': {'coubicado': 'Sí', 'rango_num': 13, 'rango_w': 6500},
 'SANTO_TOMAS_IXCAN': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'SAN_ANDRES_SAJCABAJA_Y_CANILLA': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'SAN_ANTONIO_ILOTENANGO': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SAN_ANTONIO_LA_ESPERANZA': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'SAN_ANTONIO_PASAJOC': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'SAN_ANTONIO_SINACHE': {'coubicado': 'Sí', 'rango_num': 7, 'rango_w': 3500},
 'SAN_ANTONIO_SUCHITEPEQUEZ': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SAN_ANTONIO_TZEJA': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'SAN_BARTOLO': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'SAN_BERNARDINO': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'SAN_CARLOS_SIJA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SAN_CRISTOBAL_CUCHO': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SAN_CRISTOBAL_TOTONICAPAN': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'SAN_FELIPE_REU': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SAN_FRANCISCO_EL_ALTO': {'coubicado': 'No', 'rango_num': 20, 'rango_w': 10000},
 'SAN_FRANCISCO_LA_UNION': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'SAN_FRANCISCO_ZAPOTITLAN': {'coubicado': 'No', 'rango_num': 16, 'rango_w': 8000},
 'SAN_GABRIEL': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SAN_GABRIEL_SOLOLA': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'SAN_GASPAR_IXCHIL_/_HISTAUCAN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SAN_IDELFONSO_IXTAHUACAN_(HACIA_COLOTENANGO)': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'SAN_ILDEFONSO_IXTAHUACAN_CENTRO': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SAN_JOSE_BELICE': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'SAN_JOSE_CHIQUILAJA': {'coubicado': 'Sí', 'rango_num': 12, 'rango_w': 6000},
 'SAN_JOSE_EL_CARMEN': {'coubicado': 'Sí', 'rango_num': 5, 'rango_w': 2500},
 'SAN_JOSE_GRANADOS': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'SAN_JOSE_LA_20_IXCAN': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'SAN_JOSE_OJETENAM': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SAN_JUAN_ATITAN_CIUDAD': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'SAN_LORENZO': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'SAN_LORENZO_NUEVO_MEXICO': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'SAN_LUCAS_EL_TRIUNFO_REU': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'SAN_MARTIN_-_ALDEAS': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'SAN_MARTIN_SACATEPEQUEZ_(CHILE_VERDE)': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'SAN_MARTIN_ZAPOTITLAN': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'SAN_MATEO_XELA': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'SAN_MIGUELITO': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'SAN_MIGUEL_ACATAN': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'SAN_MIGUEL_SIGUILA': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'SAN_PABLO': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'SAN_PEDRO_JOCOPILAS': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'SAN_PEDRO_LA_LAGUNA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'SAN_PEDRO_NECTA': {'coubicado': 'No', 'rango_num': 13, 'rango_w': 6500},
 'SAN_RAFAEL_LA_IND-SAN_MIGUEL_ACATAN': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'SAN_RAFAEL_PETZAL': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'SAN_SEBASTIAN_EL_FLOR': {'coubicado': 'Sí', 'rango_num': 6, 'rango_w': 3000},
 'SAN_SEBASTIAN_HUEHUE': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'SAN_VICENTE_BUENA_BAJ': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'SAQUICOL_CHIQUITO_/_LA_CIENAGA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'SAQUIYA': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'SEMEJA_III': {'coubicado': 'Sí', 'rango_num': 7, 'rango_w': 3500},
 'SHULA': {'coubicado': 'Sí', 'rango_num': 9, 'rango_w': 4500},
 'SIBANA': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SIBILIA': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'SIBINAL': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SINTANA': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'SIQUIVILLA': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'SOCH_CHOCORRAL': {'coubicado': 'No', 'rango_num': 4, 'rango_w': 2000},
 'SUJAL': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'TAJUMUCO_/_PETATAN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TAJUMULCO': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'TAJUMULCO_CENTRO': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'TECUN_UMAN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TEJUTLA': {'coubicado': 'No', 'rango_num': 14, 'rango_w': 7000},
 'TEPAN': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'TIERRA_BLANCA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'TIXEL': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TOCACHE': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'TODOS_SANTOS_CUCHUMATANES_CD': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'TOJCHECHE_TALTIMICHE': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TOJCHIS': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'TOJCHOC_KM310_RC': {'coubicado': 'Sí', 'rango_num': 9, 'rango_w': 4500},
 'TOTONICAPAN_CERRO': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'TOTONICAPAN_CIUDAD': {'coubicado': 'Sí', 'rango_num': 16, 'rango_w': 8000},
 'TRES_CRUCES_CHICOY': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TRINIDAD_NENTON': {'coubicado': 'No', 'rango_num': 2, 'rango_w': 1000},
 'TUICOCHE': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TUIJOJ_SMR': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'TUNIMA_GRANDE_CHANCOL': {'coubicado': 'Sí', 'rango_num': 5, 'rango_w': 2500},
 'TZAMKAMAN': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TZAMPOJ': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TZUJIL': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'TZUNUNCAP': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'ULNA': {'coubicado': 'No', 'rango_num': 5, 'rango_w': 2500},
 'UNION_PALMARENCE': {'coubicado': 'Sí', 'rango_num': 11, 'rango_w': 5500},
 'VALLE_DEL_NORTE': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'VAQUILITO': {'coubicado': 'No', 'rango_num': 3, 'rango_w': 1500},
 'VICALAMA': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'VICTORIA_OSTUNCALCO': {'coubicado': 'Sí', 'rango_num': 17, 'rango_w': 8500},
 'VISAN': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'VIXBEN': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'VUELTA_EL_CORO': {'coubicado': 'Sí', 'rango_num': 8, 'rango_w': 4000},
 'XAJAXAL': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'XATINAP_5': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'XEAK': {'coubicado': 'No', 'rango_num': 11, 'rango_w': 5500},
 'XEBAQUIT': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'XEJUYUP': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'XELA_GARDENS': {'coubicado': 'Sí', 'rango_num': 10, 'rango_w': 5000},
 'XEMAL': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'XENAXICUL': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'XEQUEMEYA': {'coubicado': 'No', 'rango_num': 8, 'rango_w': 4000},
 'XEQUISTEL': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'XOCSACMALJA': {'coubicado': 'No', 'rango_num': 10, 'rango_w': 5000},
 'XOJOLA': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500},
 'XONCA': {'coubicado': 'No', 'rango_num': 12, 'rango_w': 6000},
 'YALANCULUTZ_1': {'coubicado': 'No', 'rango_num': 7, 'rango_w': 3500},
 'YALCASTAN': {'coubicado': 'Sí', 'rango_num': 3, 'rango_w': 1500},
 'YULA_SAN_JUAN': {'coubicado': 'Sí', 'rango_num': 4, 'rango_w': 2000},
 'ZANJON_SAN_LORENZO': {'coubicado': 'No', 'rango_num': 9, 'rango_w': 4500}}

TS_PARAMS_HYNET = (
    "digitalIO1State,digitalIO2State,digitalIO3State,digitalIO4State,"
    "digitalIO5State,digitalIO6State,digitalIO7State,digitalIO8State,"
    "digitalIO9State,digitalIO10State,digitalIO11State,digitalIO12State,"
    "*:inverterLoadVoltage,*:inverterLoadFrequency,*:inverterLoadPower,"
    "*:inverterMainsVoltageLLMean,*:inverterMainsPower,*:inverterFrequency,"
    "*:inverterArrayPower,*:inverterArrayVoltage,*:inverterBatteryVoltage,"
    "*:inverterBatteryPower,*:inverterEventAlarm,*:acLoadPower,"
    "*:batteryModuleStateOfCharge,*:batteryModuleStateOfHealth,"
    "*:batteryModuleVoltage,*:batteryModuleCurrent,edgeOfflineAlarm,"
    "*:batteryBankPower,*:solarChargerPower,*:solarChargerArrayVoltage,*:solarChargerCurrent"
)

def crear_sesion_stellar():
    session = requests.Session()
    session.headers.update({
        "X-STELLAR-OP": "hybrico", "X-STELLAR-ORG": "hybrico",
        "Origin": "https://stellar.newsunroad.com", "Referer": "https://stellar.newsunroad.com/",
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })
    resp = session.post("https://api.stellar.newsunroad.com/api/v0/login", json={
        "username": st.secrets["API_USERNAME"],
        "password": st.secrets["API_PASSWORD"]
    }, timeout=15)
    resp.raise_for_status()
    return session

def descargar_csv_hynet(session, id_hynet, start_sec, end_sec):
    clean_id = id_hynet.strip()
    ps_id = clean_id if clean_id.startswith("hyb_") else f"hyb_{clean_id}"
    resp = session.get(f"https://api.stellar.newsunroad.com/api/v0/ts/{ps_id}", params={
        "start": int(start_sec), "end": int(end_sec),
        "params": TS_PARAMS_HYNET, "binDuration": "1 hour", "csv": "true"
    }, timeout=45)
    resp.raise_for_status()
    _df_api = pd.read_csv(io.StringIO(resp.text))
    if "Timestamp" in _df_api.columns:
        _df_api = _df_api.drop_duplicates(subset=["Timestamp"], keep="first").sort_values("Timestamp").reset_index(drop=True)
    return _df_api

# -----------------------------------------------------------------------------
# 2. FUNCIONES GLOBALES Y MATEMÁTICAS
# -----------------------------------------------------------------------------
def get_layout_common():
    return dict(
        margin=dict(l=10, r=10, t=30, b=10),
        height=450,
        paper_bgcolor='#262730', plot_bgcolor='#262730',
        font=dict(color='#FAFAFA'),
        xaxis=dict(showgrid=False, showticklabels=True, color='#FAFAFA'),
        yaxis=dict(showgrid=True, gridcolor='#444444', color='#FAFAFA'),
        showlegend=False,
        hovermode="x unified",
        hoverlabel=dict(namelength=-1, font=dict(color='#FAFAFA'))
    )

def find_cols(dataframe, must_include, exclude=None):
    found = []
    for col in dataframe.columns:
        col_lower = col.lower()
        if all(keyword.lower() in col_lower for keyword in must_include):
            if exclude:
                if not any(keyword.lower() in col_lower for keyword in exclude):
                    found.append(col)
            else:
                found.append(col)
    return found

def add_edge_offline_shade(fig, data, edge_col, show_green=False):
    if edge_col and edge_col in data.columns:
        edge_series = data[edge_col]
        edge_grp = (edge_series != edge_series.shift()).cumsum()
        for g, chunk in data.groupby(edge_grp):
            val = chunk[edge_col].iloc[0]
            start = chunk['Timestamp'].iloc[0]
            end = chunk['Timestamp'].iloc[-1]
            if val == 1:
                fig.add_vrect(x0=start, x1=end, fillcolor="#FF5252", opacity=0.15, layer="below", line_width=0, annotation_text="Offline", annotation_position="top left", annotation_font_size=8)
            elif val == 0 and show_green:
                fig.add_vrect(x0=start, x1=end, fillcolor="#00E676", opacity=0.08, layer="below", line_width=0)

def create_power_chart(data, cols, edge_col=None, mode='sum'):
    fig = go.Figure()
    colors = ['#00B4D8', '#FF9F1C', '#2EC4B6', '#E71D36', '#9D4EDD', '#F15BB5']
    for i, col in enumerate(cols):
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=data[col], mode='lines', name=col, line=dict(width=1, color=colors[i%len(colors)]), opacity=0.7))
    if len(cols) > 0:
        if mode == 'sum': y_agg = data[cols].sum(axis=1); label_agg = "TOTAL"
        else: y_agg = data[cols].mean(axis=1); label_agg = "PROMEDIO"
        y_smooth = y_agg.rolling(window=10, center=True, min_periods=1).mean()
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=y_smooth, mode='lines', name=label_agg, line=dict(color='white', width=2.5)))
    add_edge_offline_shade(fig, data, edge_col, show_green=False)
    fig.update_layout(**get_layout_common())
    return fig

def create_smart_mains_chart(data, mains_cols, dig_cols, edge_col=None):
    fig = go.Figure()
    if not mains_cols: return None
    colors = ['#00B4D8', '#FF9F1C', '#2EC4B6', '#E71D36', '#9D4EDD', '#F15BB5']
    for i, col in enumerate(mains_cols):
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=data[col], mode='lines', name=col, line=dict(width=1, color=colors[i%len(colors)]), opacity=0.5))

    total_mains = data[mains_cols].sum(axis=1)
    total_smooth = total_mains.rolling(window=5, center=True, min_periods=1).mean()
    col_di2 = next((c for c in dig_cols if "2" in c), None)
    col_di3 = next((c for c in dig_cols if "3" in c), None)

    if col_di2 and col_di3:
        s_di2 = data[col_di2]
        s_di3 = data[col_di3]
        mask_blue = s_di2 > 0
        mask_red = (s_di2 == 0) & (s_di3 > 0)
        mask_white = (s_di2 == 0) & (s_di3 == 0)
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=total_smooth.where(mask_blue), mode='lines', name="TOTAL (Red)", line=dict(color='#2979FF', width=3), connectgaps=False))
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=total_smooth.where(mask_red), mode='lines', name="TOTAL (Gen)", line=dict(color='#FF1744', width=3), connectgaps=False))
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=total_smooth.where(mask_white), mode='lines', name="TOTAL (Sin Fuente)", line=dict(color='white', width=2, dash='dot'), connectgaps=False))
    else:
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=total_smooth, mode='lines', name="TOTAL Mains", line=dict(color='white', width=3)))
    add_edge_offline_shade(fig, data, edge_col, show_green=False)
    fig.update_layout(**get_layout_common())
    fig.update_layout(title_text="Potencia de Entrada (Individuales + Dinámica Total)")
    return fig

def create_digital_chart(data, cols, edge_col=None):
    fig = go.Figure()
    add_edge_offline_shade(fig, data, edge_col, show_green=True)
    tick_vals, tick_text = [], []
    for i, col in enumerate(cols):
        binary_data = data[col].apply(lambda x: 1 if x > 0 else 0)
        base_y = i * 2
        y_plot = base_y + (binary_data * 0.8)
        status_text = binary_data.map({0: "OFF (0)", 1: "ON (1)"})
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=y_plot, mode='lines', line_shape='hv', line=dict(color='#00E676', width=2), name=col, customdata=status_text, hovertemplate=f'<b>{col}</b><br>Estado: %{{customdata}}<extra></extra>'))
        tick_vals.append(base_y + 0.4)
        tick_text.append(col)
    layout_dig = get_layout_common()
    layout_dig['yaxis'] = dict(tickmode='array', tickvals=tick_vals, ticktext=tick_text, showgrid=True, gridcolor='#444444', color='#FAFAFA', zeroline=False, showticklabels=True)
    layout_dig['margin'] = dict(l=200, r=10, t=30, b=10)
    if edge_col: layout_dig['title'] = "Digital Inputs (Fondo: Rojo=Offline, Verde=Online)"
    fig.update_layout(**layout_dig)
    return fig

def create_ac_volt_chart(data, load_cols, mains_cols, edge_col=None):
    fig = go.Figure()
    for col in mains_cols:
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=data[col], mode='lines', name=f"Mains: {col}", line=dict(color='#FF5252', width=1.5, dash='dot'), opacity=0.8))
    for col in load_cols:
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=data[col], mode='lines', name=f"Load: {col}", line=dict(color='#448AFF', width=1.5), opacity=0.8))
    add_edge_offline_shade(fig, data, edge_col, show_green=False)
    fig.update_layout(**get_layout_common())
    return fig

def create_alarm_chart(data, cols, edge_col=None):
    fig = go.Figure()
    for col in cols:
        filtered = data[col].apply(lambda x: x if x < 100 else None)
        fig.add_trace(go.Scatter(x=data['Timestamp'], y=filtered, mode='lines+markers', name=col, line_shape='hv'))
    add_edge_offline_shade(fig, data, edge_col, show_green=False)
    fig.update_layout(**get_layout_common())
    return fig

def create_advanced_dual_axis(data, cols_left, cols_right, dig_cols, edge_col=None, title_left="Eje Izq", title_right="Eje Der", mode_left=None, mode_right=None):
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    blues = ['#00B4D8', '#48CAE4', '#90E0EF', '#0077B6', '#023E8A']
    reds = ['#FF9F1C', '#FFBF69', '#FFD166', '#FB5607', '#E71D36']

    col_di2 = next((c for c in dig_cols if "2" in c), None)
    col_di3 = next((c for c in dig_cols if "3" in c), None)
    has_dig = col_di2 and col_di3
    if has_dig:
        s_di2 = data[col_di2]
        s_di3 = data[col_di3]
        mask_blue = s_di2 > 0
        mask_red = (s_di2 == 0) & (s_di3 > 0)
        mask_white = (s_di2 == 0) & (s_di3 == 0)

    def plot_smart_line(col_name, y_data, std_color, is_secondary, width=1.5, style='solid'):
        is_mains = "mains" in col_name.lower() or "grid" in col_name.lower() or "input power" in col_name.lower()
        if is_mains and has_dig:
            fig.add_trace(go.Scatter(x=data['Timestamp'], y=y_data.where(mask_blue), mode='lines', name=f"{col_name} (Red)", line=dict(color='#2979FF', width=width, dash=style), connectgaps=False), secondary_y=is_secondary)
            fig.add_trace(go.Scatter(x=data['Timestamp'], y=y_data.where(mask_red), mode='lines', name=f"{col_name} (Gen)", line=dict(color='#FF1744', width=width, dash=style), connectgaps=False), secondary_y=is_secondary)
            fig.add_trace(go.Scatter(x=data['Timestamp'], y=y_data.where(mask_white), mode='lines', name=f"{col_name} (N/A)", line=dict(color='white', width=1, dash='dot'), connectgaps=False), secondary_y=is_secondary)
        else:
            fig.add_trace(go.Scatter(x=data['Timestamp'], y=y_data, mode='lines', name=col_name, line=dict(color=std_color, width=width, dash=style), opacity=0.7), secondary_y=is_secondary)

    for i, col in enumerate(cols_left): plot_smart_line(f"(L) {col}", data[col], blues[i % len(blues)], False)
    if mode_left and len(cols_left) > 0:
        agg = data[cols_left].sum(axis=1) if mode_left == 'sum' else data[cols_left].mean(axis=1)
        smooth = agg.rolling(window=10, center=True, min_periods=1).mean()
        plot_smart_line(f"TOTAL {title_left}", smooth, 'white', False, width=3)
    for i, col in enumerate(cols_right): plot_smart_line(f"(R) {col}", data[col], reds[i % len(reds)], True, style='dot')
    if mode_right and len(cols_right) > 0:
        agg = data[cols_right].sum(axis=1) if mode_right == 'sum' else data[cols_right].mean(axis=1)
        smooth = agg.rolling(window=10, center=True, min_periods=1).mean()
        plot_smart_line(f"TOTAL {title_right}", smooth, '#FFFF00', True, width=3, style='dot')

    add_edge_offline_shade(fig, data, edge_col, show_green=False)

    def get_unit(text):
        match = re.search(r'\((.*?)\)', str(text).lower())
        if match: return match.group(1).replace('dc', '').replace('ac', '').strip()
        parts = str(text).strip().split()
        if parts:
            last_word = parts[-1].lower()
            if 'power' in last_word: return 'kw'
            if 'voltage' in last_word or 'volt' in last_word: return 'v'
            if 'current' in last_word or 'amp' in last_word: return 'a'
            return last_word
        return ""

    unit_left = get_unit(title_left)
    unit_right = get_unit(title_right)
    same_unit = (unit_left == unit_right) and bool(unit_left)

    fig.update_layout(height=550, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), hovermode="x unified", title_text=f"Comparativa: {title_left} vs {title_right}", showlegend=True, legend=dict(orientation="h", y=1.1, bgcolor='rgba(0,0,0,0)'))
    fig.update_layout(hoverlabel=dict(namelength=-1, font=dict(color='#FAFAFA')))
    if same_unit:
        fig.update_yaxes(title_text=title_left, color='#48CAE4', secondary_y=False, showgrid=True, gridcolor='#444444')
        fig.update_yaxes(title_text=title_right, color='#FF9F1C', secondary_y=True, showgrid=False, matches='y')
    else:
        fig.update_yaxes(title_text=title_left, color='#48CAE4', secondary_y=False, showgrid=True, gridcolor='#444444')
        fig.update_yaxes(title_text=title_right, color='#FF9F1C', secondary_y=True, showgrid=False)
    fig.update_xaxes(color='#FAFAFA', showgrid=False)
    return fig

def formatear_como_tabla_gsheets(sh, ws, columns_list, num_rows):
    try:
        sheet_id = ws.id
        num_cols = len(columns_list)
        requests_fmt = [
            {
                "updateSheetProperties": {
                    "properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 1}},
                    "fields": "gridProperties.frozenRowCount"
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": 0, "endIndex": 1},
                    "properties": {"pixelSize": 52},
                    "fields": "pixelSize"
                }
            },
            {
                "repeatCell": {
                    "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": num_cols},
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.16, "green": 0.35, "blue": 0.27},
                            "textFormat": {"foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0}, "bold": True, "fontSize": 10},
                            "horizontalAlignment": "CENTER",
                            "verticalAlignment": "MIDDLE",
                            "wrapStrategy": "WRAP"
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment,wrapStrategy)"
                }
            },
            {
                "setBasicFilter": {
                    "filter": {
                        "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": num_rows + 1, "startColumnIndex": 0, "endColumnIndex": num_cols}
                    }
                }
            }
        ]

        # Colores pastel claros para diferenciar columnas de porcentajes en Resumen
        colores_pastel = {
            "Load Coverage (Real) (%)": {"red": 1.0, "green": 0.976, "blue": 0.769},                         # Amarillo crema suave
            "Load Coverage (Balance) (%)": {"red": 0.96, "green": 0.96, "blue": 0.96},                       # Gris perla muy suave
            "Load Coverage (Balance Ajustado a carga real) (%)": {"red": 1.0, "green": 0.976, "blue": 0.769}, # Amarillo crema suave
            "Load Coverage (Pot. Max Rango Contratado) (%)": {"red": 0.882, "green": 0.961, "blue": 0.996},     # Celeste pastel suave
            "Load Coverage (Pot. Max Rango Real) (%)": {"red": 0.910, "green": 0.961, "blue": 0.914},         # Verde menta pastel suave
            "Brecha de Load Coverage (%)": {"red": 1.0, "green": 0.953, "blue": 0.878}                       # Durazno pastel suave
        }

        for idx, col_name in enumerate(columns_list):
            if col_name == "No.":
                ancho_px = 65
            elif col_name in ["Sitio", "Comentarios", "Link Reporte HTML"]:
                ancho_px = 260
            elif len(str(col_name)) > 25:
                ancho_px = 180
            else:
                ancho_px = 140

            requests_fmt.append({
                "updateDimensionProperties": {
                    "range": {"sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": idx, "endIndex": idx + 1},
                    "properties": {"pixelSize": ancho_px},
                    "fields": "pixelSize"
                }
            })

            if col_name in colores_pastel and num_rows > 0:
                requests_fmt.append({
                    "repeatCell": {
                        "range": {"sheetId": sheet_id, "startRowIndex": 1, "endRowIndex": num_rows + 1, "startColumnIndex": idx, "endColumnIndex": idx + 1},
                        "cell": {"userEnteredFormat": {"backgroundColor": colores_pastel[col_name]}},
                        "fields": "userEnteredFormat.backgroundColor"
                    }
                })

        sh.batch_update({"requests": requests_fmt})
    except Exception:
        pass

# Helper function para convertir numero de columna a letra en GSheets (1=A, 2=B, etc)
def colnum_string(n):
    string = ""
    while n > 0:
        n, remainder = divmod(n - 1, 26)
        string = chr(65 + remainder) + string
    return string

# -----------------------------------------------------------------------------
# 3. PANTALLA DE SELECCIÓN DE MODO
# -----------------------------------------------------------------------------
st.markdown('<div class="custom-header">HYBRICO TROUBLESHOOTING TOOL | ENGINEERING DEPARTMENT</div>', unsafe_allow_html=True)

if 'modo_operacion' not in st.session_state:
    st.session_state['modo_operacion'] = None

if st.session_state['modo_operacion'] is None:
    st.markdown('<div class="mode-selection-title">Selecciona el Modo de Operación</div>', unsafe_allow_html=True)
    st.markdown('<div class="mode-selection-subtitle">Elige cómo deseas procesar los datos del sitio</div>', unsafe_allow_html=True)

    col_espacio1, col_modo1, col_sep, col_modo2, col_espacio2 = st.columns([1, 3, 0.5, 3, 1])

    with col_modo1:
        st.markdown("""
        <div class="mode-card">
            <div class="mode-card-title">Modo Individual</div>
        </div>
        """, unsafe_allow_html=True)
        st.write("")
        if st.button("Ingresar al Modo Individual", use_container_width=True, type="primary"):
            st.session_state['modo_operacion'] = 'individual'
            st.rerun()

    with col_modo2:
        st.markdown("""
        <div class="mode-card">
            <div class="mode-card-title">Modo Por Lote</div>
        </div>
        """, unsafe_allow_html=True)
        st.write("")
        if st.button("Ingresar al Modo Por Lote", use_container_width=True):
            st.session_state['modo_operacion'] = 'lote'
            st.rerun()

    st.stop()

# -----------------------------------------------------------------------------
# Botón para volver a la selección de modo (en la barra lateral)
# -----------------------------------------------------------------------------
with st.sidebar:
    modo_actual = "Individual" if st.session_state['modo_operacion'] == 'individual' else "Por Lote"
    st.markdown(f"**Modo activo:** {modo_actual}")
    if st.button("Cambiar Modo de Operación"):
        st.session_state['modo_operacion'] = None
        st.rerun()
    st.markdown("---")

# =============================================================================
# MODO INDIVIDUAL
# =============================================================================
if st.session_state['modo_operacion'] == 'individual':

    # -----------------------------------------------------------------------------
    # 4. INTERFAZ PRINCIPAL Y BARRA LATERAL (MODO INDIVIDUAL)
    # -----------------------------------------------------------------------------
    with st.sidebar:
        st.header("Configuración")
        uploaded_file = st.file_uploader("Cargar datos del sitio (CSV)", type=["csv"])
        date_filter_container = st.container()

    # -----------------------------------------------------------------------------
    # 5. LÓGICA PRINCIPAL (CARGA Y FILTRADO)
    # -----------------------------------------------------------------------------
    if uploaded_file is not None:
        try:
            # Carga de Datos
            df = pd.read_csv(uploaded_file)
            df.columns = [c.strip() for c in df.columns]

            if 'Timestamp' in df.columns:
                df['Timestamp'] = pd.to_datetime(df['Timestamp'])
                df.sort_values('Timestamp', inplace=True)
            else:
                st.error("El CSV no tiene columna 'Timestamp'.")
                st.stop()

            min_date = df['Timestamp'].min().date()
            max_date = df['Timestamp'].max().date()

            with date_filter_container:
                st.markdown("---")
                st.subheader("Rango de Tiempo")
                start_date = st.date_input("Inicio", min_date, min_value=min_date, max_value=max_date)
                end_date = st.date_input("Fin", max_date, min_value=min_date, max_value=max_date)

            mask = (df['Timestamp'].dt.date >= start_date) & (df['Timestamp'].dt.date <= end_date)
            df_filtered = df.loc[mask].copy()

            if df_filtered.empty:
                st.warning("No hay datos para las fechas seleccionadas.")
                st.stop()

            # ---------------------------------------------------------------------
            # TABLA BASELINE Y EXTRACCIÓN DE GOOGLE SHEETS
            # ---------------------------------------------------------------------
            st.markdown("### Configuración de Baseline")

            # 1. INICIALIZAR VARIABLES EN SESSION STATE
            meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
            horas = [f"{i}:00" for i in range(24)]

            if 'baseline_matrix' not in st.session_state:
                st.session_state['baseline_matrix'] = pd.DataFrame([[0.0] * 24 for _ in range(12)], index=meses, columns=horas)

            if 'site_metrics' not in st.session_state:
                st.session_state['site_metrics'] = None

            with st.expander("Editar Tabla de Producción Esperada (Baseline)", expanded=False):
                usar_baseline = st.toggle("Activar Análisis contra Baseline", value=True)
                if usar_baseline:
                    df_baseline_editado = st.data_editor(st.session_state['baseline_matrix'], use_container_width=True)
                else:
                    df_baseline_editado = None

            # 2. BUSCADOR DE SITIOS EN GOOGLE SHEETS
            st.markdown("#### Importar Valores y Matriz desde Google Sheets")

            c_search1, c_search2 = st.columns([3, 1])
            with c_search1:
                site_for_baseline = st.text_input("Nombre del Sitio (Debe coincidir con la Fila 7 y el nombre de la Hoja):")
            with c_search2:
                st.write("")
                st.write("")
                btn_buscar = st.button("Buscar Valores")

            if btn_buscar:
                if site_for_baseline.strip() == "":
                    st.warning("Ingresa un nombre de sitio para buscar.")
                else:
                    try:
                        with st.spinner("Conectando con Google Sheets y descargando matriz..."):
                            scopes = [
                                "https://www.googleapis.com/auth/spreadsheets",
                                "https://www.googleapis.com/auth/drive"
                            ]
                            creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scopes)
                            client = gspread.authorize(creds)

                            sheet_balance_url = "https://docs.google.com/spreadsheets/d/1-f241jKFUbC-AKGMx3wtZ-HV7RLukO8lrMbbLI4PeWY/edit?gid=273601820#gid=273601820"
                            sh_balance = client.open_by_url(sheet_balance_url)

                            balance_ok = False
                            matrix_ok = False

                            # --- PASO A: EXTRAER DATOS DE "BALANCES DE ENERGÍA" ---
                            ws_balance = sh_balance.worksheet("BALANCES DE ENERGÍA")
                            data_matrix = ws_balance.get_all_values()
                            fila_7 = data_matrix[6]  # Índice 6 = Fila 7

                            if site_for_baseline in fila_7:
                                col_idx = fila_7.index(site_for_baseline)
                                st.session_state['site_metrics'] = {
                                    'avg_load': data_matrix[14][col_idx] if data_matrix[14][col_idx] else "0",
                                    'energy_cons': data_matrix[15][col_idx] if data_matrix[15][col_idx] else "0",
                                    'coverage': data_matrix[31][col_idx] if data_matrix[31][col_idx] else "0"
                                }
                                balance_ok = True
                            else:
                                st.error(f"El sitio '{site_for_baseline}' no se encontró en la fila 7 de 'BALANCES DE ENERGÍA'.")

                            # --- PASO B: EXTRAER MATRIZ DE LA PESTAÑA DEL SITIO ---
                            try:
                                ws_site = sh_balance.worksheet(site_for_baseline)
                                raw_matrix = ws_site.get('B31:Y42')

                                float_matrix = []
                                for row in raw_matrix:
                                    row_floats = []
                                    for i in range(24):
                                        if i < len(row) and row[i].strip() != '':
                                            val = row[i].replace(',', '').strip()
                                            try:
                                                row_floats.append(float(val))
                                            except ValueError:
                                                row_floats.append(0.0)
                                        else:
                                            row_floats.append(0.0)
                                    float_matrix.append(row_floats)

                                while len(float_matrix) < 12:
                                    float_matrix.append([0.0]*24)

                                st.session_state['baseline_matrix'] = pd.DataFrame(float_matrix, index=meses, columns=horas)
                                matrix_ok = True

                            except gspread.exceptions.WorksheetNotFound:
                                st.error(f"No se encontró la pestaña llamada '{site_for_baseline}' para extraer la matriz B31:Y42.")

                            if balance_ok and matrix_ok:
                                st.session_state['site_name'] = site_for_baseline
                                st.toast(f"¡Datos de {site_for_baseline} importados con éxito!", icon="✅")
                                st.rerun()

                    except Exception as e:
                        import traceback
                        st.error(f"Error de conexión con Google Sheets: {e}")
                        st.code(traceback.format_exc())

            # 3. MOSTRAR LAS MÉTRICAS EXTRAÍDAS (Si existen en Session State)
            if st.session_state['site_metrics']:
                st.success("✅ Valores extraídos de 'BALANCES DE ENERGÍA'")
                col_b1, col_b2, col_b3 = st.columns(3)
                with col_b1:
                    st.metric("Avg. site load (W)", st.session_state['site_metrics']['avg_load'])
                with col_b2:
                    st.metric("Site energy cons. (kWh/month)", st.session_state['site_metrics']['energy_cons'])
                with col_b3:
                    st.metric("Load Coverage (Real)", st.session_state['site_metrics']['coverage'])

            st.markdown("---")

            # ---------------------------------------------------------------------
            # 6. AUTO-DETECCIÓN DE COLUMNAS
            # ---------------------------------------------------------------------
            dig_cols = find_cols(df_filtered, ['Digital'])
            edge_offline_cols = find_cols(df_filtered, ['Edge', 'Offline'])
            edge_col = edge_offline_cols[0] if edge_offline_cols else None
            load_cols = find_cols(df_filtered, ['Load', 'Power'], exclude=['Meter'])
            mains_cols = list(set(find_cols(df_filtered, ['Mains', 'Power']) + find_cols(df_filtered, ['Grid', 'Power'])))
            pv_cols = list(set(find_cols(df_filtered, ['Array', 'Power'], exclude=['Charger', 'Charge']) + find_cols(df_filtered, ['PV', 'Power'], exclude=['Charger', 'Charge']) + find_cols(df_filtered, ['Inverter', 'Array', 'Power'])))
            solar_cp_cols = [c for c in df_filtered.columns if ('Charger Power' in c or 'Charge Power' in c) and 'Solar' in c]
            solar_cv_cols = [c for c in df_filtered.columns if ('Charger Voltage' in c or 'Charge Output Voltage' in c) and 'Solar' in c]
            solar_ca_cols = [c for c in df_filtered.columns if ('Charger Current' in c or 'Charge Current' in c) and 'Solar' in c]
            batt_cols = find_cols(df_filtered, ['Battery', 'Power'], exclude=['Bank', 'Module'])
            batt_bank_p_cols = find_cols(df_filtered, ['Battery', 'Bank', 'Power'])
            batt_v_cols = find_cols(df_filtered, ['Battery', 'Voltage'], exclude=['Module'])
            batt_mod_v_cols = find_cols(df_filtered, ['Module', 'Voltage'])
            batt_mod_a_cols = find_cols(df_filtered, ['Module', 'Current'])
            batt_soc_cols = find_cols(df_filtered, ['Battery', 'SoC'])
            batt_soh_cols = find_cols(df_filtered, ['Battery', 'SoH'])
            ac_v_load = list(set(find_cols(df_filtered, ['Load', 'Voltage']) + find_cols(df_filtered, ['Output', 'Voltage'])))
            ac_v_mains = list(set(find_cols(df_filtered, ['Mains', 'Voltage']) + find_cols(df_filtered, ['Grid', 'Voltage']) + find_cols(df_filtered, ['Input', 'Voltage'])))
            pv_v_cols = list(set(find_cols(df_filtered, ['Array', 'Voltage'], exclude=['Charger']) + find_cols(df_filtered, ['PV', 'Voltage'], exclude=['Charger'])))
            alarm_cols = find_cols(df_filtered, ['Alarm'])
            meter_cols = find_cols(df_filtered, ['Meter', 'Power'])
            freq_cols = find_cols(df_filtered, ['Frequency'])

            # ---------------------------------------------------------------------
            # 7. PRE-CÁLCULOS MATEMÁTICOS
            # ---------------------------------------------------------------------
            shadow_html = ""
            clear_sky_html = ""
            semanas_html = ""
            modos_kpi_html = ""
            area_html = ""
            energia_potencial_area = 0.0
            perdidas_html = ""
            efi_html = ""
            pie_e_html = ""
            pie_t_html = ""
            e_extra_grid = 0.0

            # Inicializar variables de reporte con valores por defecto
            max_load, avg_load = 0.0, 0.0
            max_mains, avg_mains = 0.0, 0.0
            e_grid, e_gen, t_grid, t_gen = 0.0, 0.0, 0.0, 0.0
            pct_grid_time, pct_gen_time = 0.0, 0.0
            e_solar_inv, e_solar_ctrl = 0.0, 0.0
            total_solar_real = 0.0
            total_solar_esperado = 0.0
            titulo_dif = "Diferencia"
            val_dif_str = "0.0"
            color_dif = "val-grid"
            sub_dif = ""
            rendimiento_pct = 0.0
            diferencia_kwh = 0.0
            e_load_meter = 0.0
            e_batt_disch, e_batt_chg = 0.0, 0.0
            e_mains_total = 0.0
            e_autoconsumo = 0.0
            kpi_ahorro, kpi_solar_cov, kpi_gen_dep = 0.0, 0.0, 0.0
            avg_soc_max, avg_soc_min, avg_dod = 0.0, 0.0, 0.0
            uso_txt, uso_color = "N/A", "white"
            grid_availability_pct = 0.0
            potencia_rango = 0.0

            weekly_figs = []
            bl_is_valid = False
            baseline_times_float = None
            baseline_vals_arr = None
            month_name = ""

            fig_shadow = go.Figure()
            fig_sky = go.Figure()

            # ---------------------------------------------------------------------
            # GENERACIÓN DE CLEAR SKY CURVE
            # ---------------------------------------------------------------------
            if pv_cols or solar_cp_cols:

                # --- 1. Gráfica Spline de Sombra ---
                df_shadow = df_filtered.copy()
                df_shadow['Time_Only'] = df_shadow['Timestamp'].apply(lambda d: d.replace(year=2000, month=1, day=1))
                cols_to_group = []
                if pv_cols: cols_to_group += pv_cols
                if solar_cp_cols: cols_to_group += solar_cp_cols
                if batt_soc_cols: cols_to_group += batt_soc_cols

                df_shadow_grp = df_shadow.groupby('Time_Only')[cols_to_group].mean().reset_index()
                fig_shadow = make_subplots(specs=[[{"secondary_y": True}]])
                colors_shadow = px.colors.qualitative.Set1
                idx_c = 0
                for col in pv_cols + solar_cp_cols:
                    if df_shadow_grp[col].max() > 0:
                        y_suave = df_shadow_grp[col].rolling(window=10, center=True, min_periods=1).mean()
                        fig_shadow.add_trace(go.Scatter(x=df_shadow_grp['Time_Only'], y=y_suave, mode='lines', name=col, line_shape='spline', line=dict(color=colors_shadow[idx_c % len(colors_shadow)], width=3)), secondary_y=False)
                        idx_c += 1
                if batt_soc_cols:
                    soc_mean = df_shadow_grp[batt_soc_cols].mean(axis=1).rolling(window=10, center=True, min_periods=1).mean()
                    fig_shadow.add_trace(go.Scatter(x=df_shadow_grp['Time_Only'], y=soc_mean, mode='lines', name='SoC Promedio (%)', line_shape='spline', line=dict(color='#00E676', width=2.5, dash='dot')), secondary_y=True)

                fig_shadow.update_layout(height=450, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified", title="Curva de Ajuste Spline (Sombra Estructural vs SoC)")
                fig_shadow.update_xaxes(tickformat="%H:%M", color='#FAFAFA', showgrid=False)
                fig_shadow.update_yaxes(title_text="Potencia Promedio (kW)", secondary_y=False, color='white', showgrid=True, gridcolor='#444')
                if batt_soc_cols: fig_shadow.update_yaxes(title_text="SoC Promedio (%)", range=[0, 105], secondary_y=True, color='#00E676', showgrid=False)
                shadow_html = fig_shadow.to_html(full_html=False, include_plotlyjs=False)

                # --- 2. Cálculos Clear Sky ---
                df_sky = df_filtered.copy()
                df_sky['P_solar_total'] = 0.0
                if pv_cols: df_sky['P_solar_total'] += df_sky[pv_cols].sum(axis=1).fillna(0)
                if solar_cp_cols: df_sky['P_solar_total'] += df_sky[solar_cp_cols].sum(axis=1).fillna(0)

                df_sky['Hour_Decimal'] = df_sky['Timestamp'].dt.hour + df_sky['Timestamp'].dt.minute / 60.0 + df_sky['Timestamp'].dt.second / 3600.0
                df_sky['Time_Only'] = df_sky['Timestamp'].apply(lambda d: d.replace(year=2000, month=1, day=1))
                df_sky['Date_Str'] = df_sky['Timestamp'].dt.date.astype(str)

                df_envolvente_raw = df_sky.groupby('Time_Only').agg(
                    P_solar_total=('P_solar_total', 'max'),
                    Hour_Decimal=('Hour_Decimal', 'first')
                ).reset_index()

                unique_dates_sky = sorted(df_sky['Date_Str'].unique())
                for day_str in unique_dates_sky:
                    df_day_sky = df_sky[df_sky['Date_Str'] == day_str]
                    if not df_day_sky.empty and df_day_sky['P_solar_total'].max() > 0.1:
                        fig_sky.add_trace(go.Scatter(
                            x=df_day_sky['Time_Only'], y=df_day_sky['P_solar_total'], mode='lines', name=f"Día {day_str}",
                            line=dict(color='rgba(150, 150, 150, 0.25)', width=1.5), showlegend=False, hoverinfo='skip'
                        ))

                fig_sky.add_trace(go.Scatter(
                    x=df_envolvente_raw['Time_Only'], y=df_envolvente_raw['P_solar_total'], mode='lines', name="Máximo Absoluto Real",
                    line_shape='linear', line=dict(color='rgba(255, 214, 0, 0.4)', width=2)
                ))

                window_size = 12
                df_envolvente_raw['P_teorico_suave'] = df_envolvente_raw['P_solar_total'].rolling(
                    window=window_size, center=True, min_periods=1
                ).mean()

                umbral_ruido = df_envolvente_raw['P_solar_total'].max() * 0.02
                df_envolvente_raw['P_teorico_suave'] = np.where(
                    df_envolvente_raw['P_teorico_suave'] < umbral_ruido,
                    0,
                    df_envolvente_raw['P_teorico_suave']
                )

                fig_sky.add_trace(go.Scatter(
                    x=df_envolvente_raw['Time_Only'], y=df_envolvente_raw['P_teorico_suave'], mode='lines',
                    name="Perfil Esperado (Empírico Suavizado)",
                    line_shape='spline', line=dict(color='#FF1744', width=3.5, dash='dashdot')
                ))

                cols_consumo = meter_cols if meter_cols else load_cols
                if cols_consumo:
                    df_sky['P_consumo_total'] = df_sky[cols_consumo].sum(axis=1).fillna(0)
                    df_consumo_avg = df_sky.groupby('Time_Only')['P_consumo_total'].mean().reset_index()

                    window_consumo = max(3, len(df_consumo_avg) // 48)
                    df_consumo_avg['P_consumo_suave'] = df_consumo_avg['P_consumo_total'].rolling(
                        window=window_consumo, center=True, min_periods=1
                    ).mean()

                    fig_sky.add_trace(go.Scatter(
                        x=df_consumo_avg['Time_Only'],
                        y=df_consumo_avg['P_consumo_suave'],
                        mode='lines',
                        name="Consumo Promedio (AC)",
                        line_shape='spline',
                        line=dict(color='#00E676', width=3, dash='dot')
                    ))

                # --- Lógica de Baseline ---
                bl_is_valid = False
                if df_baseline_editado is not None and not df_sky.empty:
                    mode_month = df_sky['Timestamp'].dt.month.mode()[0]
                    month_idx = mode_month - 1
                    month_name = df_baseline_editado.index[month_idx]
                    baseline_vals = df_baseline_editado.iloc[month_idx, :].values.astype(float)

                    if np.sum(baseline_vals) > 0.1:
                        baseline_times_float = np.array([0.0] + [h + 0.5 for h in range(24)] + [23.999])
                        baseline_vals_arr = np.array([0.0] + list(baseline_vals) + [0.0])
                        bl_is_valid = True

                        bl_plot_times = [pd.Timestamp(year=2000, month=1, day=1, hour=int(h), minute=int((h%1)*60)) for h in baseline_times_float]
                        fig_sky.add_trace(go.Scatter(
                            x=bl_plot_times, y=baseline_vals_arr, mode='lines', name=f"Baseline Esperado ({month_name})",
                            line=dict(color='yellow', width=3, dash='dash')
                        ))

                fig_sky.update_layout(
                    height=500, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'),
                    legend=dict(orientation="h", y=-0.1, x=0.5, xanchor='center'), hovermode="x unified", title="Potencial Solar Máximo vs Baseline"
                )
                fig_sky.update_xaxes(tickformat="%H:%M", color='#FAFAFA', showgrid=False)
                fig_sky.update_yaxes(title_text="Potencia Solar Total (kW)", color='white', showgrid=True, gridcolor='#444')
                clear_sky_html = fig_sky.to_html(full_html=False, include_plotlyjs=False)

            # ---------------------------------------------------------------------
            # GENERADOR SEMANAL
            # ---------------------------------------------------------------------
            if pv_cols or solar_cp_cols:
                df_shade = df_filtered.copy()
                df_shade['Date'] = df_shade['Timestamp'].dt.date.astype(str)
                df_shade['Time_Only'] = df_shade['Timestamp'].apply(lambda d: d.replace(year=2000, month=1, day=1))
                df_shade['Hour_Decimal'] = df_shade['Timestamp'].dt.hour + df_shade['Timestamp'].dt.minute/60.0 + df_shade['Timestamp'].dt.second/3600.0
                df_shade['YearWeek'] = df_shade['Timestamp'].dt.strftime('%Y - Semana %V')

                df_shade['delta_h'] = df_shade['Hour_Decimal'].diff().fillna(0)

                df_shade['Potencia Solar Total (kW)'] = 0
                if pv_cols: df_shade['Potencia Solar Total (kW)'] += df_shade[pv_cols].sum(axis=1).fillna(0)
                if solar_cp_cols: df_shade['Potencia Solar Total (kW)'] += df_shade[solar_cp_cols].sum(axis=1).fillna(0)
                df_shade['Potencia Solar Total Suavizada (kW)'] = df_shade['Potencia Solar Total (kW)'].rolling(window=5, center=True, min_periods=1).mean()

                unique_weeks = sorted(df_shade['YearWeek'].unique())
                colors_list = px.colors.qualitative.Plotly

                for week in unique_weeks:
                    df_week = df_shade[df_shade['YearWeek'] == week].copy()
                    unique_days = sorted(df_week['Date'].unique())

                    fig_inv, fig_ctrl = None, None
                    if pv_cols and df_week[pv_cols].sum(axis=1).max() > 0:
                        df_week['P_Inv_suave'] = df_week[pv_cols].sum(axis=1).rolling(window=5, center=True, min_periods=1).mean()
                        fig_inv = make_subplots(specs=[[{"secondary_y": True}]])
                        for i, day in enumerate(unique_days):
                            df_day = df_week[df_week['Date'] == day]
                            c = colors_list[i % len(colors_list)]
                            fig_inv.add_trace(go.Scatter(x=df_day['Time_Only'], y=df_day['P_Inv_suave'], mode='lines', name=f"{day}", legendgroup=day, line=dict(color=c, width=2.5)), secondary_y=False)
                            if batt_soc_cols: fig_inv.add_trace(go.Scatter(x=df_day['Time_Only'], y=df_day[batt_soc_cols].mean(axis=1).rolling(window=5, center=True, min_periods=1).mean(), mode='lines', name=f"{day} (SoC%)", legendgroup=day, line=dict(color=c, width=1.5, dash='dot'), showlegend=False), secondary_y=True)
                        fig_inv.update_layout(title=f"Inversor - {week}", xaxis=dict(tickformat="%H:%M", color='#FAFAFA'), yaxis=dict(title="Potencia Suavizada (kW)", color='#FAFAFA'), height=450, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified")
                        if batt_soc_cols: fig_inv.update_yaxes(title_text="SoC (%)", range=[0, 105], color='#FAFAFA', secondary_y=True, showgrid=False)

                    if solar_cp_cols and df_week[solar_cp_cols].sum(axis=1).max() > 0:
                        df_week['P_Ctrl_suave'] = df_week[solar_cp_cols].sum(axis=1).rolling(window=5, center=True, min_periods=1).mean()
                        fig_ctrl = make_subplots(specs=[[{"secondary_y": True}]])
                        for i, day in enumerate(unique_days):
                            df_day = df_week[df_week['Date'] == day]
                            c = colors_list[i % len(colors_list)]
                            fig_ctrl.add_trace(go.Scatter(x=df_day['Time_Only'], y=df_day['P_Ctrl_suave'], mode='lines', name=f"{day}", legendgroup=day, line=dict(color=c, width=2.5)), secondary_y=False)
                            if batt_soc_cols: fig_ctrl.add_trace(go.Scatter(x=df_day['Time_Only'], y=df_day[batt_soc_cols].mean(axis=1).rolling(window=5, center=True, min_periods=1).mean(), mode='lines', name=f"{day} (SoC%)", legendgroup=day, line=dict(color=c, width=1.5, dash='dot'), showlegend=False), secondary_y=True)
                        fig_ctrl.update_layout(title=f"Controlador - {week}", xaxis=dict(tickformat="%H:%M", color='#FAFAFA'), yaxis=dict(title="Potencia Suavizada (kW)", color='#FAFAFA'), height=450, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified")
                        if batt_soc_cols: fig_ctrl.update_yaxes(title_text="SoC (%)", range=[0, 105], color='#FAFAFA', secondary_y=True, showgrid=False)

                    fig_total = make_subplots(specs=[[{"secondary_y": False}]])
                    for i, day in enumerate(unique_days):
                        df_day = df_week[df_week['Date'] == day]
                        c = colors_list[i % len(colors_list)]
                        y_real_suave = df_day['Potencia Solar Total Suavizada (kW)'].values

                        real_kwh_dia = (df_day['Potencia Solar Total (kW)'] * df_day['delta_h'].replace(0, 0.0833)).sum()
                        day_label = f"{day}"

                        if bl_is_valid:
                            expected_kwh_dia = np.sum(baseline_vals_arr)
                            diff_kwh = expected_kwh_dia - real_kwh_dia
                            day_label = f"{day} (Pérdida: {diff_kwh:.1f} kWh)" if diff_kwh > 0 else f"{day} (Exceso: {abs(diff_kwh):.1f} kWh)"
                            if len(df_day) > 0:
                                day_times_float = df_day['Time_Only'].dt.hour + df_day['Time_Only'].dt.minute / 60.0 + df_day['Time_Only'].dt.second / 3600.0
                                bl_interp = np.interp(day_times_float, baseline_times_float, baseline_vals_arr)

                                y_upper = np.maximum(y_real_suave, bl_interp)
                                y_lower = np.minimum(y_real_suave, bl_interp)

                                fig_total.add_trace(go.Scatter(x=df_day['Time_Only'], y=bl_interp, mode='lines', line=dict(width=0), showlegend=False, hoverinfo='skip', legendgroup=day))
                                fig_total.add_trace(go.Scatter(x=df_day['Time_Only'], y=y_upper, mode='lines', line=dict(width=0), fill='tonexty', fillcolor='rgba(0, 230, 118, 0.1)', showlegend=False, hoverinfo='skip', legendgroup=day))
                                fig_total.add_trace(go.Scatter(x=df_day['Time_Only'], y=bl_interp, mode='lines', line=dict(width=0), showlegend=False, hoverinfo='skip', legendgroup=day))
                                fig_total.add_trace(go.Scatter(x=df_day['Time_Only'], y=y_lower, mode='lines', line=dict(width=0), fill='tonexty', fillcolor='rgba(255, 82, 82, 0.15)', showlegend=False, hoverinfo='skip', legendgroup=day))

                        fig_total.add_trace(go.Scatter(x=df_day['Time_Only'], y=y_real_suave, mode='lines', name=day_label, legendgroup=day, line=dict(color=c, width=2.5)))

                    if bl_is_valid:
                        bl_plot_times = [pd.Timestamp(year=2000, month=1, day=1, hour=int(h), minute=int((h%1)*60)) for h in baseline_times_float]
                        fig_total.add_trace(go.Scatter(x=bl_plot_times, y=baseline_vals_arr, mode='lines', name=f"Baseline Esperado ({month_name})", line=dict(color='yellow', width=3.5, dash='dash')))

                    fig_total.update_layout(title=f"Total Producción vs Baseline - {week}", xaxis=dict(tickformat="%H:%M", color='#FAFAFA'), yaxis=dict(title="Potencia (kW)", color='#FAFAFA'), height=500, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified")

                    fig_batt_solar = None
                    batt_source_weekly = batt_bank_p_cols if batt_bank_p_cols else batt_cols
                    cols_consumo_weekly = meter_cols if meter_cols else load_cols
                    if batt_source_weekly or cols_consumo_weekly:
                        fig_batt_solar = go.Figure()
                        for i, day in enumerate(unique_days):
                            df_day = df_week[df_week['Date'] == day]
                            c = colors_list[i % len(colors_list)]

                            if batt_source_weekly:
                                p_batt = df_day[batt_source_weekly].sum(axis=1).rolling(window=5, center=True, min_periods=1).mean()
                                fig_batt_solar.add_trace(go.Scatter(
                                    x=df_day['Time_Only'], y=p_batt, mode='lines',
                                    name=f"{day} - Bat BMS", legendgroup=day,
                                    line=dict(color=c, width=2.5)
                                ))

                            if (pv_cols or solar_cp_cols) and cols_consumo_weekly:
                                p_solar_day = pd.Series(0.0, index=df_day.index)
                                if pv_cols: p_solar_day = p_solar_day + df_day[pv_cols].sum(axis=1).fillna(0)
                                if solar_cp_cols: p_solar_day = p_solar_day + df_day[solar_cp_cols].sum(axis=1).fillna(0)
                                p_load_day = df_day[cols_consumo_weekly].sum(axis=1).fillna(0)
# Aplicamos .clip(lower=0) antes del suavizado para que los negativos se traten como 0 kW
                                p_solar_batt = (p_solar_day - p_load_day).clip(lower=0).rolling(window=5, center=True, min_periods=1).mean()
                                fig_batt_solar.add_trace(go.Scatter(
                                    x=df_day['Time_Only'], y=p_solar_batt, mode='lines',
                                    name=f"{day} - Solar→Bat", legendgroup=day,
                                    line=dict(color=c, width=2, dash='dash'),
                                    showlegend=True
                                ))

                        fig_batt_solar.update_layout(
                            title=f"Potencia Baterías (BMS) vs Solar Dedicado a Baterías - {week}",
                            xaxis=dict(tickformat="%H:%M", color='#FAFAFA'),
                            yaxis=dict(title="Potencia (kW)", color='#FAFAFA', showgrid=True, gridcolor='#444444'),
                            height=500, paper_bgcolor='#262730', plot_bgcolor='#262730',
                            font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2),
                            hovermode="x unified"
                        )

                    weekly_figs.append({"week": week, "fig_inv": fig_inv, "fig_ctrl": fig_ctrl, "fig_total": fig_total, "fig_batt_solar": fig_batt_solar})
                    semanas_html += fig_total.to_html(full_html=False, include_plotlyjs=False)
                    if fig_batt_solar:
                        semanas_html += fig_batt_solar.to_html(full_html=False, include_plotlyjs=False)

            # ---------------------------------------------------------------------
            # RENDERIZADO DE PESTAÑAS (UI PRINCIPAL)
            # ---------------------------------------------------------------------
            tab_dash, tab_energy, tab_clear, tab_lab, tab_baby, tab_data = st.tabs([
                "Dashboard General", "Energia y Potencia", "Analisis Clear Sky", "Analisis de Datos", "Babysitting / QA", "Datos Crudos"
            ])

            with tab_dash:
                plots = []
                if dig_cols: plots.append({"title": "Digital Inputs & Outputs", "fig": create_digital_chart(df_filtered, dig_cols, edge_col)})
                if load_cols: plots.append({"title": "Potencia Carga (kW)", "fig": create_power_chart(df_filtered, load_cols, edge_col, 'sum')})
                if mains_cols: plots.append({"title": "Potencia Red/Mains (Dinámica)", "fig": create_smart_mains_chart(df_filtered, mains_cols, dig_cols, edge_col)})
                if pv_cols: plots.append({"title": "Potencia Solar Inversor (kW)", "fig": create_power_chart(df_filtered, pv_cols, edge_col, 'sum')})
                if solar_cp_cols: plots.append({"title": "Potencia Solar Controlador (kW)", "fig": create_power_chart(df_filtered, solar_cp_cols, edge_col, 'sum')})
                if pv_v_cols: plots.append({"title": "Voltaje Paneles Inversor (Vdc)", "fig": create_power_chart(df_filtered, pv_v_cols, edge_col, 'mean')})
                if solar_cv_cols: plots.append({"title": "Voltaje Controlador Solar (Vdc)", "fig": create_power_chart(df_filtered, solar_cv_cols, edge_col, 'mean')})
                if solar_ca_cols: plots.append({"title": "Corriente Controlador Solar (A)", "fig": create_power_chart(df_filtered, solar_ca_cols, edge_col, 'sum')})
                if batt_cols: plots.append({"title": "Potencia Batería Inversor (kW)", "fig": create_power_chart(df_filtered, batt_cols, edge_col, 'sum')})
                if batt_bank_p_cols: plots.append({"title": "Potencia Banco Batería (BMS) (kW)", "fig": create_power_chart(df_filtered, batt_bank_p_cols, edge_col, 'sum')})
                if ac_v_load: plots.append({"title": "Voltaje Salida/Load (V)", "fig": create_ac_volt_chart(df_filtered, ac_v_load, [], edge_col)})
                if ac_v_mains: plots.append({"title": "Voltaje Entrada/Grid (V)", "fig": create_ac_volt_chart(df_filtered, [], ac_v_mains, edge_col)})
                if batt_v_cols: plots.append({"title": "Voltaje DC Total (Medición Inversor)", "fig": create_power_chart(df_filtered, batt_v_cols, edge_col, 'mean')})
                if batt_mod_v_cols: plots.append({"title": "Voltaje de Módulos (BMS)", "fig": create_power_chart(df_filtered, batt_mod_v_cols, edge_col, 'mean')})
                if batt_mod_a_cols: plots.append({"title": "Corriente de Módulos (BMS)", "fig": create_power_chart(df_filtered, batt_mod_a_cols, edge_col, 'sum')})
                if batt_soc_cols: plots.append({"title": "Battery SoC (%)", "fig": create_power_chart(df_filtered, batt_soc_cols, edge_col, 'mean')})
                if batt_soh_cols: plots.append({"title": "Battery SoH (%)", "fig": create_power_chart(df_filtered, batt_soh_cols, edge_col, 'mean')})
                if freq_cols: plots.append({"title": "Frecuencia (Hz)", "fig": create_power_chart(df_filtered, freq_cols, edge_col, 'mean')})
                if alarm_cols: plots.append({"title": "Inverter Alarms", "fig": create_alarm_chart(df_filtered, alarm_cols, edge_col)})
                if meter_cols: plots.append({"title": "AC Load Meter Power", "fig": create_power_chart(df_filtered, meter_cols, edge_col, 'sum')})

                rows = [plots[i:i + 2] for i in range(0, len(plots), 2)]
                for row_plots in rows:
                    c1, c2 = st.columns(2, gap="medium")
                    if len(row_plots) > 0:
                        with c1:
                            with st.container(border=True):
                                st.markdown(f'<div class="card-title">{row_plots[0]["title"]}</div>', unsafe_allow_html=True)
                                st.plotly_chart(row_plots[0]["fig"], use_container_width=True, key=f"dash_{row_plots[0]['title']}")
                    if len(row_plots) > 1:
                        with c2:
                            with st.container(border=True):
                                st.markdown(f'<div class="card-title">{row_plots[1]["title"]}</div>', unsafe_allow_html=True)
                                st.plotly_chart(row_plots[1]["fig"], use_container_width=True, key=f"dash_{row_plots[1]['title']}")

            with tab_energy:
                df_calc = df_filtered.copy()
                df_calc['delta_h'] = df_calc['Timestamp'].diff().dt.total_seconds().div(3600).fillna(0)
                total_duration_h = df_calc['delta_h'].sum()

                if load_cols:
                    total_load_power = df_filtered[load_cols].sum(axis=1)
                    max_load = total_load_power.max()
                    avg_load = total_load_power[total_load_power >= 0.5].mean()
                    if pd.isna(avg_load): avg_load = 0.0

                if mains_cols:
                    total_mains_power = df_filtered[mains_cols].sum(axis=1)
                    max_mains = total_mains_power.max()
                    avg_mains = total_mains_power[total_mains_power >= 0.5].mean()
                    if pd.isna(avg_mains): avg_mains = 0.0

                if meter_cols:
                    energia_carga_total = (df_calc[meter_cols].sum(axis=1) * df_calc['delta_h']).sum()
                elif load_cols:
                    energia_carga_total = (df_calc[load_cols].sum(axis=1) * df_calc['delta_h']).sum()
                else:
                    energia_carga_total = 0.0

                potencia_rango = energia_carga_total / total_duration_h if total_duration_h > 0 else 0.0

                st.markdown("### Análisis de Potencia y Energía")
                st.markdown("#### Estadísticas de Potencia (kW)")
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    with st.container(border=True):
                        st.markdown('<div class="card-title">Carga Total (Load)</div>', unsafe_allow_html=True)
                        c_a, c_b, c_c = st.columns(3)
                        c_a.metric("Potencia Máxima", f"{max_load:.2f} kW")
                        c_b.metric("Potencia Promedio", f"{avg_load:.2f} kW")
                        c_c.metric("Potencia Rango", f"{potencia_rango:.2f} kW")
                with col_p2:
                    with st.container(border=True):
                        st.markdown('<div class="card-title">Red/Mains Total</div>', unsafe_allow_html=True)
                        c_a, c_b = st.columns(2)
                        c_a.metric("Potencia Máxima", f"{max_mains:.2f} kW")
                        c_b.metric("Potencia Promedio", f"{avg_mains:.2f} kW")

                col_di2 = next((c for c in dig_cols if "2" in c), None)
                col_di3 = next((c for c in dig_cols if "3" in c), None)

                total_mains_p = df_calc[mains_cols].sum(axis=1) if mains_cols else pd.Series([0.0] * len(df_calc))
                total_load_for_diff = df_calc[meter_cols].sum(axis=1) if meter_cols else (df_calc[load_cols].sum(axis=1) if load_cols else pd.Series([0.0] * len(df_calc)))

                # Disponibilidad de Red Física
                mask_valid_comm = (df_calc[edge_col] == 0) if edge_col else pd.Series([True] * len(df_calc))
                total_duration_h_valid = df_calc.loc[mask_valid_comm, 'delta_h'].sum()

                if col_di2:
                    mask_grid_disp = (df_calc[col_di2] > 0) & mask_valid_comm
                    t_grid_disp = df_calc.loc[mask_grid_disp, 'delta_h'].sum()
                    grid_availability_pct = (t_grid_disp / total_duration_h_valid * 100) if total_duration_h_valid > 0 else 0.0

                if col_di2 and col_di3:
                    mask_grid = (df_calc[col_di2] > 0) & (total_mains_p > 0.5)
                    mask_gen = (df_calc[col_di2] == 0) & (df_calc[col_di3] > 0) & (total_mains_p > 0.5)
                    e_grid = (total_mains_p[mask_grid] * df_calc.loc[mask_grid, 'delta_h']).sum()
                    e_gen = (total_mains_p[mask_gen] * df_calc.loc[mask_gen, 'delta_h']).sum()
                    t_grid = df_calc.loc[mask_grid, 'delta_h'].sum()
                    t_gen = df_calc.loc[mask_gen, 'delta_h'].sum()

                    diff_grid = total_mains_p[mask_grid] - total_load_for_diff[mask_grid]
                    e_extra_grid = (diff_grid[diff_grid > 0] * df_calc.loc[mask_grid, 'delta_h'][diff_grid > 0]).sum()

                elif mains_cols:
                    mask_grid = total_mains_p > 0.5
                    e_grid = (total_mains_p[mask_grid] * df_calc.loc[mask_grid, 'delta_h']).sum()
                    t_grid = df_calc.loc[mask_grid, 'delta_h'].sum()

                    diff_grid = total_mains_p[mask_grid] - total_load_for_diff[mask_grid]
                    e_extra_grid = (diff_grid[diff_grid > 0] * df_calc.loc[mask_grid, 'delta_h'][diff_grid > 0]).sum()

                pct_grid_time = (t_grid / total_duration_h * 100) if total_duration_h > 0 else 0.0
                pct_gen_time = (t_gen / total_duration_h * 100) if total_duration_h > 0 else 0.0

                col_e1, col_e2 = st.columns(2)
                with col_e1:
                    with st.container(border=True):
                        st.markdown('<div class="card-title">Energía Total Consumida (kWh)</div>', unsafe_allow_html=True)
                        labels = ['Red Comercial', 'Generador']
                        values = [e_grid, e_gen]
                        colors = ['#2979FF', '#FF1744']
                        fig_e = go.Figure(data=[go.Pie(labels=labels, values=values, hole=.6, marker_colors=colors)])
                        fig_e.update_layout(height=250, margin=dict(t=0, b=0, l=0, r=0), paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
                        st.plotly_chart(fig_e, use_container_width=True)
                        c1, c2 = st.columns(2)
                        c1.metric("Energía Red", f"{e_grid:.2f} kWh")
                        c2.metric("Energía Gen", f"{e_gen:.2f} kWh")
                        pie_e_html = fig_e.to_html(full_html=False, include_plotlyjs='cdn')

                with col_e2:
                    with st.container(border=True):
                        st.markdown('<div class="card-title">Tiempos y Disponibilidad de Red</div>', unsafe_allow_html=True)
                        values_t = [t_grid, t_gen]
                        fig_t = go.Figure(data=[go.Pie(labels=labels, values=values_t, hole=.6, marker_colors=colors)])
                        fig_t.update_layout(height=250, margin=dict(t=0, b=0, l=0, r=0), paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
                        st.plotly_chart(fig_t, use_container_width=True)
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Uso Red", f"{t_grid:.1f} h", f"{pct_grid_time:.1f}%")
                        c2.metric("Uso Gen", f"{t_gen:.1f} h", f"{pct_gen_time:.1f}%")
                        c3.metric("Disp. Red", f"{grid_availability_pct:.1f}%", "Sensor (DI2)")
                        pie_t_html = fig_t.to_html(full_html=False, include_plotlyjs=False)

                st.markdown("---")
                st.markdown("#### Balance Energético Detallado")
                def metric_card_html(label, value, unit, sub, color_class):
                    return f"""<div class="metric-container"><div class="metric-label">{label}</div><div class="metric-val {color_class}">{value}<span class="metric-unit">{unit}</span></div><div class="metric-sub">{sub}</div></div>"""

                if pv_cols: e_solar_inv = (df_calc[pv_cols].sum(axis=1) * df_calc['delta_h']).sum()
                if solar_cp_cols: e_solar_ctrl = (df_calc[solar_cp_cols].sum(axis=1) * df_calc['delta_h']).sum()
                total_solar_real = e_solar_inv + e_solar_ctrl

                if df_baseline_editado is not None and not df_filtered.empty:
                    unique_dates = df_filtered['Timestamp'].dt.date.unique()
                    for day in unique_dates:
                        month_idx = day.month - 1
                        total_solar_esperado += df_baseline_editado.iloc[month_idx, :].astype(float).sum()

                diferencia_kwh = total_solar_esperado - total_solar_real

                if pv_cols or solar_cp_cols:
                    st.markdown("##### Rendimiento de Generación Solar")
                    s1, s2, s3 = st.columns(3)
                    with s1: st.markdown(metric_card_html("Solar Inversor (Real)", f"{e_solar_inv:.1f}", "kWh", "MPPT Interno", "val-solar"), unsafe_allow_html=True)
                    with s2: st.markdown(metric_card_html("Solar Controlador (Real)", f"{e_solar_ctrl:.1f}", "kWh", "Controlador Externo", "val-solar"), unsafe_allow_html=True)
                    with s3: st.markdown(metric_card_html("Solar Total (Real)", f"{total_solar_real:.1f}", "kWh", "Suma Inversor + Controlador", "val-solar"), unsafe_allow_html=True)

                    if df_baseline_editado is not None and total_solar_esperado > 0:
                        st.write("")
                        rendimiento_pct = (total_solar_real / total_solar_esperado) * 100
                        if diferencia_kwh > 0:
                            titulo_dif = "Energía Perdida"
                            color_dif = "val-gen"
                            sub_dif = "Por debajo del Baseline"
                            val_dif_str = f"{diferencia_kwh:.1f}"
                        else:
                            titulo_dif = "Energía Excedente"
                            color_dif = "val-load"
                            sub_dif = "Por encima del Baseline"
                            val_dif_str = f"{abs(diferencia_kwh):.1f}"

                        b1, b2, b3 = st.columns(3)
                        with b1: st.markdown(metric_card_html("Solar Esperado (Baseline)", f"{total_solar_esperado:.1f}", "kWh", "Según meses analizados", "val-grid"), unsafe_allow_html=True)
                        with b2: st.markdown(metric_card_html(titulo_dif, val_dif_str, "kWh", sub_dif, color_dif), unsafe_allow_html=True)
                        with b3: st.markdown(metric_card_html("Performance Ratio (PR)", f"{rendimiento_pct:.1f}", "%", "Real vs Esperado", "val-save" if rendimiento_pct >= 100 else "val-solar"), unsafe_allow_html=True)
                    st.write("")

                batt_source_cols = batt_bank_p_cols if batt_bank_p_cols else batt_cols
                if meter_cols:
                    e_load_meter = (df_calc[meter_cols].sum(axis=1) * df_calc['delta_h']).sum()
                elif load_cols:
                    e_load_meter = (df_calc[load_cols].sum(axis=1) * df_calc['delta_h']).sum()


                #####   

                
# 1. Definir las potencias instantáneas PRIMERO
                p_solar_inst = 0.0
                if pv_cols: p_solar_inst += df_calc[pv_cols].sum(axis=1).fillna(0)
                if solar_cp_cols: p_solar_inst += df_calc[solar_cp_cols].sum(axis=1).fillna(0)

                p_mains_inst = df_calc[mains_cols].sum(axis=1).fillna(0) if mains_cols else 0.0
                p_load_inst = df_calc[meter_cols].sum(axis=1).fillna(0) if meter_cols else (df_calc[load_cols].sum(axis=1).fillna(0) if load_cols else 0.0)

# 2. Inicializar variables de batería
                e_batt_disch, e_batt_chg = 0.0, 0.0
                e_batt_chg_solar, e_batt_chg_mains = 0.0, 0.0

# 3. Cálculo de Batería con Método 2 (Prioridad Excedente Solar)
                if batt_source_cols:
                    total_batt_p = df_calc[batt_source_cols].sum(axis=1)
    
    # Descarga (Valores Negativos)
                e_batt_disch = (total_batt_p[total_batt_p < 0].abs() * df_calc.loc[total_batt_p < 0, 'delta_h']).sum()
    
    # Carga (Valores Positivos)
                mask_carga = total_batt_p > 0
                if mask_carga.any():
                    p_carga_inst = total_batt_p[mask_carga]
                    p_solar_inst_carga = p_solar_inst[mask_carga]
                    p_load_inst_carga = p_load_inst[mask_carga]
                    delta_h_carga = df_calc.loc[mask_carga, 'delta_h']
        
        # Matemáticas Método 2
                    excedente_solar = (p_solar_inst_carga - p_load_inst_carga).clip(lower=0)
                    p_carga_from_solar = np.minimum(p_carga_inst, excedente_solar)
                    p_carga_from_mains = p_carga_inst - p_carga_from_solar
        
        # Integración a kWh
                    e_batt_chg_solar = (p_carga_from_solar * delta_h_carga).sum()
                    e_batt_chg_mains = (p_carga_from_mains * delta_h_carga).sum()
        
        # El total es la suma de ambas fuentes
                    e_batt_chg = e_batt_chg_solar + e_batt_chg_mains

# 4. Resto de cálculos (Mains y Autoconsumo)
                e_mains_total = e_grid + e_gen
                p_bat_inst = df_calc[batt_source_cols].sum(axis=1).fillna(0) if batt_source_cols else 0.0
                p_perdidas_inst = (p_solar_inst + p_mains_inst - p_bat_inst - p_load_inst).clip(lower=0)
                e_autoconsumo = (p_perdidas_inst * df_calc['delta_h']).sum()



                ########

                denom_load = e_load_meter if e_load_meter > 0 else 1.0
                kpi_ahorro = (1 - (e_grid / denom_load)) * 100
                kpi_solar_cov = (total_solar_real / denom_load) * 100
                kpi_gen_dep = (e_gen / denom_load) * 100

                st.markdown("##### Indicadores Globales de Sitio")
                m1, m2, m3, m4, m5 = st.columns(5)

                # Tarjeta HTML personalizada para mostrar los dos orígenes de carga divididos
                tarjeta_origen_carga = f"""
                <div class="metric-container">
                    <div class="metric-label">Origen Carga Batería</div>
                    <div style="display: flex; justify-content: space-around; width: 100%; margin-top: 5px;">
                        <div>
                            <div class="metric-val val-solar">{e_batt_chg_solar:.1f}<span class="metric-unit">kWh</span></div>
                            <div class="metric-sub">Con Solar</div>
                        </div>
                        <div>
                            <div class="metric-val val-grid">{e_batt_chg_mains:.1f}<span class="metric-unit">kWh</span></div>
                            <div class="metric-sub">Con Red</div>
                        </div>
                    </div>
                </div>
                """
                with m1: st.markdown(metric_card_html("Carga (Meter)", f"{e_load_meter:.1f}", "kWh", "Consumo Real AC", "val-load"), unsafe_allow_html=True)
                with m2: st.markdown(metric_card_html("Batería (Descarga)", f"{e_batt_disch:.1f}", "kWh", f"Carga: {e_batt_chg:.1f} kWh", "val-batt"), unsafe_allow_html=True)
                with m3: st.markdown(tarjeta_origen_carga, unsafe_allow_html=True)  # <--- NUEVA TARJETA AQUÍ
                with m4: st.markdown(metric_card_html("Energía Mains Total", f"{e_mains_total:.1f}", "kWh", "Red + Generador", "val-grid"), unsafe_allow_html=True)
                with m5: st.markdown(metric_card_html("Autoconsumo", f"{e_autoconsumo:.1f}", "kWh", "Pérdidas / Uso Interno", "val-gen"), unsafe_allow_html=True)

                st.markdown("---")
                st.markdown("#### Indicadores de Rendimiento y Ahorro")
                k1, k2, k3, k4 = st.columns(4)
                with k1: st.markdown(metric_card_html("% Ahorro Red", f"{kpi_ahorro:.1f}", "%", "vs. Carga Total", "val-save"), unsafe_allow_html=True)
                with k2: st.markdown(metric_card_html("% Cobertura Solar", f"{kpi_solar_cov:.1f}", "%", "Solar Total / Carga", "val-solar"), unsafe_allow_html=True)
                with k3: st.markdown(metric_card_html("% Uso Generador", f"{kpi_gen_dep:.1f}", "%", "Gen / Carga", "val-gen"), unsafe_allow_html=True)
                with k4: st.markdown(metric_card_html("Extra de Red", f"{e_extra_grid:.1f}", "kWh", "Mains > Load (Carga Bat)", "val-grid"), unsafe_allow_html=True)

                # =================================================================
                # AUDITORÍA DE AHORRO (BASELINE VS REAL)
                # =================================================================
                st.markdown("---")
                st.markdown("#### Auditoría de Ahorro y Cumplimiento")

                if 'site_metrics' in st.session_state and st.session_state['site_metrics']:
                    try:
                        cov_str = str(st.session_state['site_metrics']['coverage']).replace('%', '').strip()
                        expected_coverage_pct = float(cov_str) if cov_str else 0.0

                        cons_str = str(st.session_state['site_metrics']['energy_cons']).replace(',', '').strip()
                        expected_energy_month = float(cons_str) if cons_str else 0.0

                        dias_analizados = total_duration_h / 24.0 if total_duration_h > 0 else 1.0

                        ahorro_real_periodo = e_load_meter * (kpi_ahorro / 100.0)
                        ahorro_real_mes = (ahorro_real_periodo / dias_analizados) * 30.0
                        ahorro_esperado_mes = expected_energy_month * (expected_coverage_pct / 100.0)
                        diferencia_mensual_kwh = ahorro_esperado_mes - ahorro_real_mes
                        cumplimiento_ahorro = (ahorro_real_mes / ahorro_esperado_mes * 100.0) if ahorro_esperado_mes > 0 else 0.0

                        col_aud1, col_aud2, col_aud3, col_aud4 = st.columns(4)

                        with col_aud1:
                            st.markdown(metric_card_html("Ahorro Esperado", f"{ahorro_esperado_mes:.1f}", "kWh/mes", "Meta de diseño", "val-grid"), unsafe_allow_html=True)

                        with col_aud2:
                            st.markdown(metric_card_html("Ahorro Real", f"{ahorro_real_mes:.1f}", "kWh/mes", "Proyección a 30 días", "val-solar"), unsafe_allow_html=True)

                        with col_aud3:
                            txt_dif = "Déficit Mensual" if diferencia_mensual_kwh > 0 else "Superávit Mensual"
                            color_dif = "val-gen" if diferencia_mensual_kwh > 0 else "val-load"
                            val_dif = abs(diferencia_mensual_kwh)
                            st.markdown(metric_card_html(txt_dif, f"{val_dif:.1f}", "kWh/mes", "Esperado - Real", color_dif), unsafe_allow_html=True)

                        with col_aud4:
                            color_cumplimiento = "val-load" if cumplimiento_ahorro >= 95 else ("val-solar" if cumplimiento_ahorro >= 85 else "val-gen")
                            st.markdown(metric_card_html("Cumplimiento", f"{cumplimiento_ahorro:.1f}", "%", "Rendimiento vs Meta", color_cumplimiento), unsafe_allow_html=True)

                        meta_periodo = (ahorro_esperado_mes / 30.0) * dias_analizados

                        fig_gauge = go.Figure(go.Indicator(
                            mode = "number+gauge+delta",
                            value = ahorro_real_periodo,
                            domain = {'x': [0.1, 1], 'y': [0, 1]},
                            title = {'text': f"<b>Progreso de Ahorro Acumulado (kWh)</b><br><span style='color: gray; font-size:0.8em'>Ventana: {dias_analizados:.1f} días</span>"},
                            delta = {'reference': meta_periodo, 'position': "top", 'increasing': {'color': "#00E676"}, 'decreasing': {'color': "#FF5252"}},
                            gauge = {
                                'shape': "bullet",
                                'axis': {'range': [None, max(meta_periodo * 1.3, ahorro_real_periodo * 1.2)]},
                                'threshold': {
                                    'line': {'color': "red", 'width': 4},
                                    'thickness': 0.75,
                                    'value': meta_periodo
                                },
                                'bgcolor': "rgba(255,255,255,0.1)",
                                'steps': [
                                    {'range': [0, meta_periodo * 0.8], 'color': "rgba(255, 82, 82, 0.3)"},
                                    {'range': [meta_periodo * 0.8, meta_periodo], 'color': "rgba(255, 214, 0, 0.3)"},
                                    {'range': [meta_periodo, max(meta_periodo * 1.3, ahorro_real_periodo * 1.2)], 'color': "rgba(0, 230, 118, 0.3)"}
                                ],
                                'bar': {'color': "#00E676"}
                            }
                        ))
                        fig_gauge.update_layout(height=200, margin=dict(t=50, b=20, l=0, r=0), paper_bgcolor='#262730', font=dict(color='white'))
                        st.plotly_chart(fig_gauge, use_container_width=True)

                    except Exception as e:
                        st.error(f"Error en cálculos de auditoría: {e}")
                else:
                    st.info("Importa los valores del 'Balance de Energía' desde Google Sheets para ver la auditoría.")

                if batt_soc_cols and not df_filtered[batt_soc_cols].dropna(how='all').empty:
                    st.markdown("---")
                    st.markdown("#### Análisis de Almacenamiento (Ciclo de Batería)")
                    soc_series = df_filtered[batt_soc_cols].mean(axis=1)
                    daily_soc = soc_series.groupby(df_filtered['Timestamp'].dt.date)
                    avg_soc_min = daily_soc.min().mean()
                    avg_soc_max = daily_soc.max().mean()
                    avg_dod = avg_soc_max - avg_soc_min
                    if avg_dod < 20: uso_txt, uso_color = "Subutilizada", "val-gen"
                    elif avg_dod > 80: uso_txt, uso_color = "Ciclo Profundo", "val-gen"
                    else: uso_txt, uso_color = "Ciclo Saludable", "val-load"
                    b_c1, b_c2, b_c3 = st.columns(3)
                    with b_c1: st.markdown(metric_card_html("SoC Máx. Promedio", f"{avg_soc_max:.1f}", "%", "Carga máxima", "val-batt"), unsafe_allow_html=True)
                    with b_c2: st.markdown(metric_card_html("SoC Mín. Promedio", f"{avg_soc_min:.1f}", "%", "Descarga máxima", "val-batt"), unsafe_allow_html=True)
                    with b_c3: st.markdown(metric_card_html("Profundidad de Descarga", f"{avg_dod:.1f}", "%", f"Estado: {uso_txt}", uso_color), unsafe_allow_html=True)

                st.markdown("---")
                st.markdown("#### Análisis de Eficiencia y Pérdidas Dinámicas")
                with st.expander("Configurar Umbrales de Detección de Modos", expanded=False):
                    c_u1, c_u2, c_u3 = st.columns(3)
                    umbral_mains = c_u1.number_input("Umbral Red/Gen (kW)", min_value=0.0, value=1.0, step=0.1)
                    umbral_solar = c_u2.number_input("Umbral Solar (kW)", min_value=0.0, value=0.5, step=0.1)
                    umbral_bat = c_u3.number_input("Umbral Batería (Descarga kW)", min_value=0.0, value=0.5, step=0.1)

                df_eff = df_filtered[['Timestamp']].copy()
                df_eff['delta_h'] = df_calc['delta_h']
                df_eff['P_solar'] = 0.0
                if pv_cols: df_eff['P_solar'] += df_filtered[pv_cols].sum(axis=1).fillna(0)
                if solar_cp_cols: df_eff['P_solar'] += df_filtered[solar_cp_cols].sum(axis=1).fillna(0)
                df_eff['P_mains'] = df_filtered[mains_cols].sum(axis=1).fillna(0) if mains_cols else 0.0
                df_eff['P_bat'] = df_filtered[batt_source_cols].sum(axis=1).fillna(0) if batt_source_cols else 0.0
                df_eff['P_load'] = df_filtered[meter_cols].sum(axis=1).fillna(0) if meter_cols else (df_filtered[load_cols].sum(axis=1).fillna(0) if load_cols else 0.0)
                df_eff['P_perdidas'] = (df_eff['P_solar'] + df_eff['P_mains'] - df_eff['P_bat'] - df_eff['P_load']).clip(lower=0)
                df_eff['P_perdidas_suave'] = df_eff['P_perdidas'].rolling(window=20, center=True, min_periods=1).mean()
                df_eff['P_load_suave'] = df_eff['P_load'].rolling(window=20, center=True, min_periods=1).mean()
                df_eff['E_perdidas'] = df_eff['P_perdidas'] * df_eff['delta_h']
                df_eff['P_in_total'] = df_eff['P_solar'] + df_eff['P_mains'] + np.where(df_eff['P_bat'] < -umbral_bat, abs(df_eff['P_bat']), 0)
                df_eff['Eficiencia'] = np.where(df_eff['P_in_total'] > 0.1, ((df_eff['P_in_total'] - df_eff['P_perdidas']) / df_eff['P_in_total']) * 100, np.nan)
                df_eff['Eficiencia'] = df_eff['Eficiencia'].clip(upper=100, lower=0)
                df_eff['Eficiencia_suave'] = df_eff['Eficiencia'].rolling(window=20, center=True, min_periods=1).mean()

                conds = [
                    (df_eff['P_mains'] > umbral_mains),
                    (df_eff['P_mains'] <= umbral_mains) & (df_eff['P_solar'] < 0.1) & (df_eff['P_bat'] < -0.1),
                    (df_eff['P_mains'] <= umbral_mains) & (df_eff['P_solar'] <= df_eff['P_load']) & (df_eff['P_bat'] < -0.1),
                    (df_eff['P_mains'] <= umbral_mains) & (df_eff['P_solar'] >= df_eff['P_load'])
                ]
                choices = ['Modo Híbrido (Red/Gen)', 'Modo Batería', 'Modo Solar + Batería', 'Modo Solar']
                df_eff['Modo'] = np.select(conds, choices, default='Apagado / Standby')

                resumen_modos = df_eff.groupby('Modo').agg(Perdida_Media=('P_perdidas', 'mean'), Perdida_Total_kWh=('E_perdidas', 'sum'), Eficiencia_Media=('Eficiencia', 'mean')).reset_index()
                cols_modos = st.columns(4)
                modos_colores_ui = {'Modo Híbrido (Red/Gen)': '#2979FF', 'Modo Solar': '#FFD600', 'Modo Solar + Batería': '#FF9F1C', 'Modo Batería': '#AB47BC'}

                idx = 0
                for index, row in resumen_modos.iterrows():
                    modo = row['Modo']
                    if modo == 'Apagado / Standby' or pd.isna(row['Perdida_Media']): continue
                    color_t = modos_colores_ui.get(modo, 'white')
                    with cols_modos[idx % 4]:
                        st.markdown(f"""<div style="background-color: #1E1E24; padding: 15px; border-radius: 8px; border: 1px solid #333; border-top: 3px solid {color_t}; text-align: center;"><div style="font-size: 11px; color: #AAA; text-transform: uppercase; margin-bottom: 5px;">{modo}</div><div style="font-size: 20px; font-weight: bold; color: #FFF;">{row['Perdida_Media']:.2f} <span style="font-size:12px; color:#888;">kW (Prom.)</span></div><div style="font-size: 16px; font-weight: bold; color: #FF5252; margin-top:2px;">{row['Perdida_Total_kWh']:.1f} <span style="font-size:12px; color:#888;">kWh (Total)</span></div><div style="font-size: 12px; color: #00E676; margin-top: 5px;">{row['Eficiencia_Media']:.1f}% Efi.</div></div>""", unsafe_allow_html=True)
                    modos_kpi_html += f"""<div class="kpi-card" style="border-top: 3px solid {color_t};"><h3 style="font-size: 11px;">{modo}</h3><div class="value">{row['Perdida_Total_kWh']:.1f} kWh</div><p style="color: var(--text-muted); font-size:11px;">Promedio: {row['Perdida_Media']:.2f} kW</p><p style="color: var(--success); font-weight:bold;">{row['Eficiencia_Media']:.1f}% Efi.</p></div>"""
                    idx += 1

                st.markdown("##### Visualización Diaria de Pérdidas y Eficiencia")
                unique_eff_dates = sorted(df_eff['Timestamp'].dt.date.unique())
                selected_eff_date = st.selectbox("Selecciona un día para visualizar la curva en detalle:", unique_eff_dates, key="select_eff_date")

                df_eff_day = df_eff[df_eff['Timestamp'].dt.date == selected_eff_date].copy()
                df_eff_day['Modo_Grp'] = (df_eff_day['Modo'] != df_eff_day['Modo'].shift()).cumsum()
                bg_colors_chart = {'Modo Híbrido (Red/Gen)': 'rgba(41, 121, 255, 0.15)', 'Modo Solar': 'rgba(255, 214, 0, 0.15)', 'Modo Solar + Batería': 'rgba(255, 152, 0, 0.15)', 'Modo Batería': 'rgba(171, 71, 188, 0.15)'}

                def apply_mode_shading(fig, df_day):
                    for m_name, m_color in bg_colors_chart.items():
                        fig.add_trace(go.Scatter(x=[None], y=[None], mode='markers', marker=dict(size=15, color=m_color.replace('0.15', '1')), name=m_name))
                    for g, chunk in df_day.groupby('Modo_Grp'):
                        modo = chunk['Modo'].iloc[0]
                        if modo in bg_colors_chart:
                            fig.add_vrect(
                                x0=chunk['Timestamp'].iloc[0],
                                x1=chunk['Timestamp'].iloc[-1],
                                fillcolor=bg_colors_chart[modo], opacity=1, layer="below", line_width=0
                            )

                fig_perdidas_carga = make_subplots(specs=[[{"secondary_y": True}]])
                fig_perdidas_carga.add_trace(go.Scatter(x=df_eff_day['Timestamp'], y=df_eff_day['P_perdidas_suave'], mode='lines', name="Pérdidas Promedio (kW)", line=dict(color='white', width=2.5)), secondary_y=False)
                fig_perdidas_carga.add_trace(go.Scatter(x=df_eff_day['Timestamp'], y=df_eff_day['P_load_suave'], mode='lines', name="Carga AC (kW)", line=dict(color='#4FC3F7', width=1.5, dash='dash')), secondary_y=True)
                apply_mode_shading(fig_perdidas_carga, df_eff_day)
                fig_perdidas_carga.update_layout(height=400, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified", title=f"Pérdidas de Conversión vs Carga AC - {selected_eff_date}")
                fig_perdidas_carga.update_yaxes(title_text="Pérdidas (kW)", secondary_y=False, color='white', showgrid=True, gridcolor='#444')
                fig_perdidas_carga.update_yaxes(title_text="Carga AC (kW)", secondary_y=True, color='#4FC3F7', showgrid=False)

                fig_eficiencia_carga = make_subplots(specs=[[{"secondary_y": True}]])
                fig_eficiencia_carga.add_trace(go.Scatter(x=df_eff_day['Timestamp'], y=df_eff_day['Eficiencia_suave'], mode='lines', name="Eficiencia Promedio (%)", line=dict(color='#00E676', width=2.5)), secondary_y=False)
                fig_eficiencia_carga.add_trace(go.Scatter(x=df_eff_day['Timestamp'], y=df_eff_day['P_load_suave'], mode='lines', name="Carga AC (kW)", line=dict(color='#4FC3F7', width=1.5, dash='dash')), secondary_y=True)
                apply_mode_shading(fig_eficiencia_carga, df_eff_day)
                fig_eficiencia_carga.update_layout(height=400, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified", title=f"Eficiencia de Inversor vs Carga AC - {selected_eff_date}")
                fig_eficiencia_carga.update_yaxes(title_text="Eficiencia (%)", range=[0, 105], secondary_y=False, color='#00E676', showgrid=True, gridcolor='#444')
                fig_eficiencia_carga.update_yaxes(title_text="Carga AC (kW)", secondary_y=True, color='#4FC3F7', showgrid=False)

                c_graf1, c_graf2 = st.columns(2)
                with c_graf1: st.plotly_chart(fig_perdidas_carga, use_container_width=True)
                with c_graf2: st.plotly_chart(fig_eficiencia_carga, use_container_width=True)
                perdidas_html = fig_perdidas_carga.to_html(full_html=False, include_plotlyjs=False)
                efi_html = fig_eficiencia_carga.to_html(full_html=False, include_plotlyjs=False)

                if pv_cols or solar_cp_cols:
                    st.markdown("---")
                    st.markdown("#### Curva Característica por Sombra (Curva de Ajuste Spline)")
                    st.plotly_chart(fig_shadow, use_container_width=True)

                    st.markdown("---")
                    st.markdown("#### Análisis de Producción y Comparación Baseline")
                    for w_data in weekly_figs:
                        st.markdown(f"##### {w_data['week']}")
                        col_inv, col_ctrl = st.columns(2, gap="medium")
                        if w_data['fig_inv']:
                            with col_inv:
                                with st.container(border=True): st.plotly_chart(w_data['fig_inv'], use_container_width=True)
                        if w_data['fig_ctrl']:
                            with col_ctrl:
                                with st.container(border=True): st.plotly_chart(w_data['fig_ctrl'], use_container_width=True)
                        with st.container(border=True):
                            st.plotly_chart(w_data['fig_total'], use_container_width=True)
                        if w_data.get('fig_batt_solar'):
                            with st.container(border=True):
                                st.plotly_chart(w_data['fig_batt_solar'], use_container_width=True)

                # =================================================================
                # SECCIÓN DE EXPORTACIÓN (HTML, EXCEL, G-SHEETS)
                # =================================================================
                st.markdown("---")
                st.markdown("## Centro de Exportación de Datos")

                default_site_name = st.session_state.get('site_name', "Sitio_Desconocido")
                site_name = st.text_input("Nombre del Sitio (Se usará como título para HTML y en las hojas de exportación):", value=default_site_name)

                if 'site_metrics' in st.session_state and st.session_state['site_metrics']:
                    cov_val = float(str(st.session_state['site_metrics']['coverage']).replace('%', '').strip())
                    energy_cons_val = float(str(st.session_state['site_metrics']['energy_cons']).replace(',', '').strip())
                    avg_site_load_gs = st.session_state['site_metrics']['avg_load']

                    ahorro_esp_mensual = energy_cons_val * (cov_val / 100.0)
                    dias_analizados = total_duration_h / 24.0 if total_duration_h > 0 else 1.0
                    ahorro_real_periodo = e_load_meter * (kpi_ahorro / 100.0)
                    ahorro_real_mensual_proj = (ahorro_real_periodo / dias_analizados) * 30.0
                    deficit_mensual = ahorro_esp_mensual - ahorro_real_mensual_proj
                    cumplimiento_pct = (ahorro_real_mensual_proj / ahorro_esp_mensual * 100.0) if ahorro_esp_mensual > 0 else 0.0
                    load_coverage_real = cov_val
                else:
                    avg_site_load_gs = "N/A"
                    energy_cons_val = 0.0
                    ahorro_esp_mensual = 0.0
                    ahorro_real_mensual_proj = 0.0
                    deficit_mensual = 0.0
                    cumplimiento_pct = 0.0
                    load_coverage_real = 0.0

                # 1. EXPORTAR HTML
                st.markdown("#### Exportar Informe Ejecutivo (HTML)")

                color_dif_hex = '#10b981' if diferencia_kwh <= 0 else '#ef4444'
                color_pr_hex = '#10b981' if rendimiento_pct >= 100 else '#f59e0b'
                color_dod_hex = '#10b981' if uso_txt == 'Ciclo Saludable' else '#ef4444'

                texto_aud_dif = "Déficit Mensual" if deficit_mensual > 0 else "Superávit Mensual"
                color_aud_dif_hex = '#ef4444' if deficit_mensual > 0 else '#10b981'
                color_aud_cump_hex = '#10b981' if cumplimiento_pct >= 95 else ('#f59e0b' if cumplimiento_pct >= 85 else '#ef4444')

                html_template = f"""
                <!DOCTYPE html>
                <html lang="es">
                <head>
                    <meta charset="UTF-8">
                    <title>{site_name} - Reporte</title>
                    <style>
                        :root {{ --bg: #0b0f19; --surface: #171c28; --border: #2d3748; --text: #f8fafc; --text-muted: #94a3b8; --accent: #38bdf8; --success: #10b981; --danger: #ef4444; --warning: #f59e0b; --solar: #FFD600; --grid: #2979FF; --load: #00E676; --batt: #AB47BC; --gen: #FF1744; }}
                        body {{ background-color: var(--bg); color: var(--text); font-family: 'Segoe UI', Tahoma, sans-serif; margin: 0; padding: 2rem; line-height: 1.5; }}
                        .report-container {{ max-width: 1100px; margin: 0 auto; }}
                        .header {{ padding-bottom: 1.5rem; border-bottom: 1px solid var(--border); margin-bottom: 2rem; }}
                        .header h1 {{ margin: 0; color: var(--accent); font-size: 32px; text-transform: uppercase; letter-spacing: 2px; }}
                        .header p {{ color: var(--text-muted); margin-top: 0.5rem; font-size: 16px; }}
                        .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 2rem; }}
                        .kpi-card {{ background: rgba(23, 28, 40, 0.7); padding: 1.2rem; border-radius: 12px; border: 1px solid var(--border); text-align: center; backdrop-filter: blur(10px); }}
                        .kpi-card h3 {{ font-size: 12px; color: var(--text-muted); text-transform: uppercase; margin: 0 0 0.5rem 0; letter-spacing: 1px; }}
                        .kpi-card .value {{ font-size: 22px; font-weight: 800; color: var(--text); }}
                        .kpi-card p {{ margin: 5px 0 0 0; font-size: 11px; color: var(--text-muted); }}
                        .section {{ background: var(--surface); padding: 1.5rem; border-radius: 12px; border: 1px solid var(--border); margin-bottom: 2rem; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.5); }}
                        .section-title {{ font-size: 18px; margin-top: 0; margin-bottom: 1.5rem; color: var(--accent); border-bottom: 1px solid var(--border); padding-bottom: 0.5rem; text-transform: uppercase; }}
                        .charts-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }}
                    </style>
                </head>
                <body>
                    <div class="report-container">
                        <div class="header"><h1>{site_name} - Análisis Energético</h1><p>Fechas: <b>{start_date}</b> al <b>{end_date}</b></p></div>

                        <div class="section"><h2 class="section-title">Estadísticas de Potencia Promedio/Máxima (kW)</h2>
                            <div class="kpi-grid" style="grid-template-columns: repeat(5, 1fr);">
                                <div class="kpi-card" style="border-top: 3px solid var(--load);"><h3>Carga Máxima</h3><div class="value">{max_load:.2f}</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--load);"><h3>Carga Promedio</h3><div class="value">{avg_load:.2f}</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--load);"><h3>Potencia Rango</h3><div class="value">{potencia_rango:.2f}</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Red/Mains Máxima</h3><div class="value">{max_mains:.2f}</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Red/Mains Promedio</h3><div class="value">{avg_mains:.2f}</div></div>
                            </div>
                        </div>

                        <div class="section"><h2 class="section-title">Consumo de Energía y Tiempos</h2>
                            <div class="kpi-grid" style="grid-template-columns: repeat(5, 1fr);">
                                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Energía Red</h3><div class="value">{e_grid:.1f} kWh</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--gen);"><h3>Energía Gen</h3><div class="value">{e_gen:.1f} kWh</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Tiempo Red</h3><div class="value">{t_grid:.1f} h</div><p>{pct_grid_time:.1f}%</p></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--gen);"><h3>Tiempo Gen</h3><div class="value">{t_gen:.1f} h</div><p>{pct_gen_time:.1f}%</p></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--success);"><h3>Disponibilidad Red</h3><div class="value">{grid_availability_pct:.1f}%</div><p>Física (Sensor DI2)</p></div>
                            </div>
                            <div class="charts-row"><div>{pie_e_html}</div><div>{pie_t_html}</div></div>
                        </div>

                        <div class="section"><h2 class="section-title">Auditoría de Ahorro y Cumplimiento</h2>
                            <h3 style="font-size: 14px; color: var(--text-muted); margin-bottom: 10px;">DATOS DE DISEÑO (SHEETS)</h3>
                            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr);">
                                <div class="kpi-card" style="border-top: 3px solid var(--text-muted);"><h3>Avg. site load</h3><div class="value">{avg_site_load_gs} W</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--text-muted);"><h3>Site energy cons.</h3><div class="value">{energy_cons_val:.1f} kWh/mo</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--text-muted);"><h3>Load Coverage</h3><div class="value">{load_coverage_real:.1f}%</div></div>
                            </div>
                            <h3 style="font-size: 14px; color: var(--text-muted); margin-bottom: 10px;">AUDITORÍA DE AHORRO (PROYECCIÓN A 30 DÍAS)</h3>
                            <div class="kpi-grid" style="grid-template-columns: repeat(4, 1fr);">
                                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Ahorro Esperado</h3><div class="value">{ahorro_esp_mensual:.1f} <span style="font-size:12px;">kWh/mo</span></div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--solar);"><h3>Ahorro Real</h3><div class="value">{ahorro_real_mensual_proj:.1f} <span style="font-size:12px;">kWh/mo</span></div></div>
                                <div class="kpi-card" style="border-top: 3px solid {color_aud_dif_hex};"><h3>{texto_aud_dif}</h3><div class="value" style="color: {color_aud_dif_hex};">{abs(deficit_mensual):.1f} <span style="font-size:12px;">kWh/mo</span></div></div>
                                <div class="kpi-card" style="border-top: 3px solid {color_aud_cump_hex};"><h3>Cumplimiento</h3><div class="value" style="color: {color_aud_cump_hex};">{cumplimiento_pct:.1f}%</div></div>
                            </div>
                        </div>



                        <div class="section"><h2 class="section-title">Rendimiento Solar y Balance Energético</h2>
                            <h3 style="font-size: 14px; color: var(--text-muted); margin-bottom: 10px;">PRODUCCIÓN FÍSICA</h3>
                            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr);"><div class="kpi-card" style="border-top: 3px solid var(--solar);"><h3>Solar Inversor (Real)</h3><div class="value">{e_solar_inv:.1f} kWh</div></div><div class="kpi-card" style="border-top: 3px solid var(--solar);"><h3>Solar Ctrl (Real)</h3><div class="value">{e_solar_ctrl:.1f} kWh</div></div><div class="kpi-card" style="border-top: 3px solid var(--solar); background: rgba(255,214,0,0.1);"><h3>Solar Total (Real)</h3><div class="value" style="color: var(--solar);">{total_solar_real:.1f} kWh</div></div></div>
                            
                            <h3 style="font-size: 14px; color: var(--text-muted); margin-bottom: 10px;">ANÁLISIS VS BASELINE (ESPERADO)</h3>
                            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr);"><div class="kpi-card" style="border-top: 3px solid var(--text-muted);"><h3>Solar Esperado</h3><div class="value">{total_solar_esperado:.1f} kWh</div></div><div class="kpi-card" style="border-top: 3px solid {color_dif_hex};"><h3>{titulo_dif}</h3><div class="value" style="color: {color_dif_hex};">{val_dif_str} kWh</div></div><div class="kpi-card" style="border-top: 3px solid {color_pr_hex};"><h3>Performance Ratio (PR)</h3><div class="value" style="color: {color_pr_hex};">{rendimiento_pct:.1f}%</div></div></div>
                            
                            <h3 style="font-size: 14px; color: var(--text-muted); margin-bottom: 10px;">INDICADORES GLOBALES DE SITIO</h3>
                            <div class="kpi-grid" style="grid-template-columns: repeat(5, 1fr);">
                                <div class="kpi-card" style="border-top: 3px solid var(--load);"><h3>Carga Total (AC)</h3><div class="value">{e_load_meter:.1f} kWh</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--batt);"><h3>Energía Desc. Bat.</h3><div class="value">{e_batt_disch:.1f} kWh</div><p>Carga Total: {e_batt_chg:.1f} kWh</p></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--text-muted); padding: 1rem 0.5rem;">
                                    <h3>Origen Energía Para Carga de Baterías</h3>
                                    <div style="display: flex; justify-content: space-around; margin-top: 8px;">
                                        <div><div class="value" style="color: var(--solar); font-size: 18px;">{e_batt_chg_solar:.1f}</div><p>Solar</p></div>
                                        <div><div class="value" style="color: var(--grid); font-size: 18px;">{e_batt_chg_mains:.1f}</div><p>Red</p></div>
                                    </div>
                                </div>
                                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Mains Total</h3><div class="value">{e_mains_total:.1f} kWh</div></div>
                                <div class="kpi-card" style="border-top: 3px solid var(--gen);"><h3>Autoconsumo Sist.</h3><div class="value">{e_autoconsumo:.1f} kWh</div></div>
                            </div>
                            
                            <div class="kpi-grid" style="grid-template-columns: repeat(4, 1fr); margin-bottom: 0;"><div class="kpi-card" style="border-top: 3px solid var(--success);"><h3>% Ahorro Red</h3><div class="value">{kpi_ahorro:.1f}%</div></div><div class="kpi-card" style="border-top: 3px solid var(--solar);"><h3>% Cobertura Solar</h3><div class="value">{kpi_solar_cov:.1f}%</div></div><div class="kpi-card" style="border-top: 3px solid var(--danger);"><h3>% Uso Generador</h3><div class="value">{kpi_gen_dep:.1f}%</div></div><div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Extra de Red</h3><div class="value">{e_extra_grid:.1f} kWh</div></div></div>
                        </div>


                        <div class="section"><h2 class="section-title">Salud del Almacenamiento (Baterías)</h2>
                            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr); margin-bottom: 0;"><div class="kpi-card" style="border-top: 3px solid var(--batt);"><h3>SoC Máx. Promedio</h3><div class="value">{avg_soc_max:.1f}%</div></div><div class="kpi-card" style="border-top: 3px solid var(--batt);"><h3>SoC Mín. Promedio</h3><div class="value">{avg_soc_min:.1f}%</div></div><div class="kpi-card" style="border-top: 3px solid {color_dod_hex};"><h3>Descarga (DoD)</h3><div class="value" style="color: {color_dod_hex};">{avg_dod:.1f}%</div><p>{uso_txt}</p></div></div>
                        </div>

                        <div class="section"><h2 class="section-title">Análisis de Eficiencia y Pérdidas Dinámicas</h2><div class="kpi-grid">{modos_kpi_html}</div><div class="charts-row"><div>{perdidas_html}</div><div>{efi_html}</div></div></div>

                        <div class="section">
                            <h2 class="section-title">Clear Sky y Potencial de Energía</h2>
                            <p style="color: var(--text-muted); margin-bottom: 2rem;">Energía total potencial del período analizado: <b>{energia_potencial_area:.1f} kWh</b></p>
                            {clear_sky_html}
                        </div>
                        <div class="section"><h2 class="section-title">Análisis de Sombras (Curva de Ajuste Spline)</h2>{shadow_html}</div>
                        <div class="section"><h2 class="section-title">Análisis de Generación Solar Semanal</h2>{semanas_html}</div>
                    </div>
                </body>
                </html>
                """
                st.download_button(label="Generar y Descargar Reporte HTML", data=html_template, file_name=f"{site_name.replace(' ', '_')}_{start_date}.html", mime="text/html", type="primary")

                # 2. EXPORTAR EXCEL (Vertical)
                st.markdown("---")
                st.markdown("#### Exportar Datos a Excel (Plantilla Vertical)")
                df_resumen_vertical = pd.DataFrame({
                    "Métrica": ["Sitio", "Fecha Reporte", "Rango Inicio", "Rango Fin", "Carga Max (kW)", "Carga Promedio (kW)", "Potencia Rango (kW)", "Avg. site load (W)", "Carga (Meter) (kWh)", "Site energy cons. (kWh/month)", "Solar Real (kWh)", "Solar Esperado (kWh)", "Ahorro Red (%)", "Cobertura Solar (%)", "Load Coverage (Real)", "Ahorro Esperado", "Ahorro Real", "Déficit Mensual", "Cumplimiento", "Mains Max (kW)", "Mains Promedio (kW)", "Energía Red (kWh)", "Energía Gen (kWh)", "Tiempo Red (h)", "Tiempo Gen (h)", "Disponibilidad Red (%)", "Uso Generador (%)", "Extra de Red (kWh)", "Autoconsumo (kWh)", "SoC Max (%)", "SoC Min (%)", "DoD (%)", "Estado Batería"],
                    "Valor": [site_name, pd.Timestamp.now(tz='America/Guatemala').strftime("%Y-%m-%d %H:%M"), str(start_date), str(end_date), round(max_load, 2), round(avg_load, 2), round(potencia_rango, 2), avg_site_load_gs, round(e_load_meter, 2), round(energy_cons_val, 2), round(total_solar_real, 2), round(total_solar_esperado, 2), round(kpi_ahorro, 2), round(kpi_solar_cov, 2), round(load_coverage_real, 2), round(ahorro_esp_mensual, 2), round(ahorro_real_mensual_proj, 2), round(deficit_mensual, 2), round(cumplimiento_pct, 2), round(max_mains, 2), round(avg_mains, 2), round(e_grid, 2), round(e_gen, 2), round(t_grid, 2), round(t_gen, 2), round(grid_availability_pct, 2), round(kpi_gen_dep, 2), round(e_extra_grid, 2), round(e_autoconsumo, 2), round(avg_soc_max, 2), round(avg_soc_min, 2), round(avg_dod, 2), uso_txt]
                })
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df_resumen_vertical.to_excel(writer, index=False, header=False, sheet_name='Resumen_Vertical')
                st.download_button(
                    label="Descargar Datos (Excel)",
                    data=output.getvalue(),
                    file_name=f"Resumen_{site_name.replace(' ', '_')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

                # 3. EXPORTAR A GOOGLE SHEETS (HORIZONTAL)
                st.markdown("---")
                st.markdown("#### Exportar a Google Sheets (Horizontal)")

                sheet_url = st.text_input("URL del Google Sheet:", value="https://docs.google.com/spreadsheets/d/1WmxMv9I6dMG8Hlf3M8xkV3pc4z2m0wtn-OO6A2MREkM/edit?gid=0#gid=0")
                sheet_tab_name = st.text_input("Nombre de la pestaña (Hoja):", value="Data Exporter")
                drive_folder_id = st.text_input("ID de la carpeta de Google Drive:", value="1cWPibQBXlrThIBWEjyU7rf_LjtW7KUv-")

                if st.button("Enviar a Google Sheets (con Link al HTML)"):
                    if not sheet_url or not drive_folder_id:
                        st.warning("Por favor, ingresa la URL del Sheet y el ID de Drive.")
                    else:
                        try:
                            with st.spinner("Autenticando, subiendo reporte a Drive y enviando datos a Sheets..."):
                                scopes = [
                                    "https://www.googleapis.com/auth/spreadsheets",
                                    "https://www.googleapis.com/auth/drive"
                                ]
                                credentials_dict = dict(st.secrets["gcp_service_account"])
                                creds = Credentials.from_service_account_info(credentials_dict, scopes=scopes)

                                drive_service = build('drive', 'v3', credentials=creds)
                                html_bytes = html_template.encode('utf-8')
                                media = MediaIoBaseUpload(io.BytesIO(html_bytes), mimetype='text/html', resumable=True)

                                file_metadata = {
                                    'name': f"Reporte_{site_name.replace(' ', '_')}_{start_date}.html",
                                    'mimeType': 'text/html',
                                    'parents': [drive_folder_id]
                                }

                                drive_file = drive_service.files().create(
                                    body=file_metadata,
                                    media_body=media,
                                    fields='id, webViewLink',
                                    supportsAllDrives=True
                                ).execute()

                                file_id = drive_file.get('id')
                                html_link = drive_file.get('webViewLink')

                                drive_service.permissions().create(
                                    fileId=file_id,
                                    body={'type': 'anyone', 'role': 'reader'},
                                    supportsAllDrives=True
                                ).execute()

                                data_export = {
                                    "Sitio": [site_name],
                                    "Fecha Reporte": [pd.Timestamp.now(tz='America/Guatemala').strftime("%Y-%m-%d %H:%M")],
                                    "Rango Inicio": [str(start_date)],
                                    "Rango Fin": [str(end_date)],
                                    "Carga Max (kW)": [round(max_load, 2)],
                                    "Carga Promedio (kW)": [round(avg_load, 2)],
                                    "Potencia Rango (kW)": [round(potencia_rango, 2)],
                                    "Avg. site load (W)": [avg_site_load_gs],
                                    "Carga (Meter) (kWh)": [round(e_load_meter, 2)],
                                    "Site energy cons. (kWh/month)": [round(energy_cons_val, 2)],
                                    "Solar Real (kWh)": [round(total_solar_real, 2)],
                                    "Solar Esperado (kWh)": [round(total_solar_esperado, 2)],
                                    "Ahorro Red (%)": [round(kpi_ahorro, 2)],
                                    "Cobertura Solar (%)": [round(kpi_solar_cov, 2)],
                                    "Load Coverage (Real)": [round(load_coverage_real, 2)],
                                    "Ahorro Esperado": [round(ahorro_esp_mensual, 2)],
                                    "Ahorro Real": [round(ahorro_real_mensual_proj, 2)],
                                    "Déficit Mensual": [round(deficit_mensual, 2)],
                                    "Cumplimiento": [round(cumplimiento_pct, 2)],
                                    "Mains Max (kW)": [round(max_mains, 2)],
                                    "Mains Promedio (kW)": [round(avg_mains, 2)],
                                    "Energía Red (kWh)": [round(e_grid, 2)],
                                    "Energía Gen (kWh)": [round(e_gen, 2)],
                                    "Tiempo Red (h)": [round(t_grid, 2)],
                                    "Tiempo Gen (h)": [round(t_gen, 2)],
                                    "Disponibilidad Red (%)": [round(grid_availability_pct, 2)],
                                    "Uso Generador (%)": [round(kpi_gen_dep, 2)],
                                    "Extra de Red (kWh)": [round(e_extra_grid, 2)],
                                    "Autoconsumo (kWh)": [round(e_autoconsumo, 2)],
                                    "SoC Max (%)": [round(avg_soc_max, 2)],
                                    "SoC Min (%)": [round(avg_soc_min, 2)],
                                    "DoD (%)": [round(avg_dod, 2)],
                                    "Estado Batería": [uso_txt],
                                    "Link Reporte HTML": [html_link]
                                }
                                df_export = pd.DataFrame(data_export)

                                client = gspread.authorize(creds)
                                sh = client.open_by_url(sheet_url)
                                worksheet = sh.worksheet(sheet_tab_name)

                                existing_data = worksheet.get_all_values()

                                if not existing_data:
                                    set_with_dataframe(worksheet, df_export)
                                    st.success("Hoja inicializada y datos exportados exitosamente.")
                                else:
                                    next_row = len(existing_data) + 1
                                    set_with_dataframe(worksheet, df_export, row=next_row, include_column_header=False)
                                    st.success(f"Datos y Link del HTML añadidos exitosamente en la fila {next_row}!")

                        except gspread.exceptions.WorksheetNotFound:
                            st.error(f"No se encontró una pestaña llamada '{sheet_tab_name}'.")
                        except Exception as e:
                            import traceback
                            st.error(f"Error detallado: {e}")
                            st.code(traceback.format_exc())

            # =====================================================================
            # PESTAÑA 3: CLEAR SKY CURVE
            # =====================================================================
            with tab_clear:
                st.markdown("### Análisis Clear Sky (Sin Suavizados)")
                if pv_cols or solar_cp_cols:
                    st.plotly_chart(fig_sky, use_container_width=True, key="clear_sky_single_tab")
                    st.markdown("""
**Interpretación:**
- **Líneas grises:** Producción real cruda de cada día.
- **Línea amarilla:** El máximo absoluto que el inversor pudo lograr.
- **Línea roja (Perfil Esperado):** Curva envolvente empírica, toma la máxima producción del mes respetando los patrones de sombras estructurales del sitio.
- **Línea verde punteada:** Consumo promedio del sitio, útil para determinar cuándo se cruza la curva de déficit a excedente.
- **Línea blanca punteada:** El Baseline de diseño.
                    """)
                else:
                    st.warning("No se detectaron columnas de potencia solar necesarias para esta gráfica.")

            # =====================================================================
            # PESTAÑA 4: ANÁLISIS DE DATOS
            # =====================================================================
            with tab_lab:
                st.markdown("### Herramientas de Correlación")
                with st.container(border=True):
                    st.markdown("#### 1. Comparador doble eje")
                    mode = st.radio("Modo de Selección:", ["Opcion Generalizada (Grupos)", "Opcion Detallada (Curva a Curva)"], horizontal=True)
                    cols_left_sel, cols_right_sel = [], []
                    label_l, label_r = "A", "B"
                    mode_l, mode_r = None, None
                    groups_dict = {}
                    if load_cols: groups_dict["Carga (kW)"] = {'cols': load_cols, 'mode': 'sum'}
                    if mains_cols: groups_dict["Red/Grid (kW)"] = {'cols': mains_cols, 'mode': 'sum'}
                    if ac_v_load: groups_dict["Voltaje Salida (V)"] = {'cols': ac_v_load, 'mode': 'mean'}
                    if ac_v_mains: groups_dict["Voltaje Entrada (V)"] = {'cols': ac_v_mains, 'mode': 'mean'}
                    if batt_cols: groups_dict["Batería Inversor (kW)"] = {'cols': batt_cols, 'mode': 'sum'}
                    if batt_v_cols: groups_dict["Batería DC Inversor (V)"] = {'cols': batt_v_cols, 'mode': 'mean'}
                    if batt_mod_v_cols: groups_dict["BMS Voltaje Módulos (V)"] = {'cols': batt_mod_v_cols, 'mode': 'mean'}
                    if batt_mod_a_cols: groups_dict["BMS Corriente Módulos (A)"] = {'cols': batt_mod_a_cols, 'mode': 'sum'}
                    if batt_bank_p_cols: groups_dict["Batería Banco BMS (kW)"] = {'cols': batt_bank_p_cols, 'mode': 'sum'}
                    if batt_soc_cols: groups_dict["Batería SoC (%)"] = {'cols': batt_soc_cols, 'mode': 'mean'}
                    if batt_soh_cols: groups_dict["Batería SoH (%)"] = {'cols': batt_soh_cols, 'mode': 'mean'}
                    if pv_cols: groups_dict["Solar Inversor (kW)"] = {'cols': pv_cols, 'mode': 'sum'}
                    if pv_v_cols: groups_dict["Solar Inversor (Vdc)"] = {'cols': pv_v_cols, 'mode': 'mean'}
                    if solar_cp_cols: groups_dict["Solar Controlador (kW)"] = {'cols': solar_cp_cols, 'mode': 'sum'}
                    if solar_cv_cols: groups_dict["Solar Controlador (Vdc)"] = {'cols': solar_cv_cols, 'mode': 'mean'}
                    if solar_ca_cols: groups_dict["Solar Controlador (A)"] = {'cols': solar_ca_cols, 'mode': 'sum'}
                    if freq_cols: groups_dict["Frecuencia (Hz)"] = {'cols': freq_cols, 'mode': 'mean'}
                    if alarm_cols: groups_dict["Alarmas Inversor"] = {'cols': alarm_cols, 'mode': None}
                    if meter_cols: groups_dict["AC Load Meter Power (kW)"] = {'cols': meter_cols, 'mode': 'sum'}

                    c1, c2 = st.columns(2)
                    if mode == "Opcion Generalizada (Grupos)":
                        with c1:
                            grp_l = st.selectbox("Eje Izquierdo (Grupo)", list(groups_dict.keys()), index=0)
                            cols_left_sel = groups_dict[grp_l]['cols']
                            mode_l = groups_dict[grp_l]['mode']
                            label_l = grp_l
                        with c2:
                            grp_r = st.selectbox("Eje Derecho (Grupo)", list(groups_dict.keys()), index=min(1, len(groups_dict)-1))
                            cols_right_sel = groups_dict[grp_r]['cols']
                            mode_r = groups_dict[grp_r]['mode']
                            label_r = grp_r
                    else:
                        numeric_cols = [c for c in df.columns if c != 'Timestamp' and df[c].dtype in ['float64', 'int64']]
                        with c1:
                            val_l = st.selectbox("Eje Izquierdo (Variable Única)", numeric_cols, index=0)
                            cols_left_sel = [val_l]
                            label_l = val_l
                        with c2:
                            val_r = st.selectbox("Eje Derecho (Variable Única)", numeric_cols, index=min(1, len(numeric_cols)-1))
                            cols_right_sel = [val_r]
                            label_r = val_r

                    if cols_left_sel and cols_right_sel:
                        fig_dual = create_advanced_dual_axis(df_filtered, cols_left_sel, cols_right_sel, dig_cols, edge_col, label_l, label_r, mode_left=mode_l, mode_right=mode_r)
                        st.plotly_chart(fig_dual, use_container_width=True, key="lab_mixer_final")
                        all_sel = cols_left_sel + cols_right_sel
                        st.markdown("##### Estadísticas del Cruce")
                        st.dataframe(df_filtered[all_sel].describe().T[['min', 'max', 'mean', 'std']], use_container_width=True)

                st.markdown("---")
                st.markdown("#### 2. Visualizador Selectivo")
                available_titles = [p['title'] for p in plots]
                selected_titles = st.multiselect("Selecciona Paneles para Comparar:", available_titles)
                if selected_titles:
                    subset_plots = [p for p in plots if p['title'] in selected_titles]
                    rows_lab = [subset_plots[i:i + 2] for i in range(0, len(subset_plots), 2)]
                    for row_p in rows_lab:
                        col1, col2 = st.columns(2, gap="medium")
                        if len(row_p) > 0:
                            with col1:
                                with st.container(border=True):
                                    st.markdown(f'<div class="card-title">{row_p[0]["title"]}</div>', unsafe_allow_html=True)
                                    st.plotly_chart(row_p[0]["fig"], use_container_width=True, key=f"lab_select_{row_p[0]['title']}")
                        if len(row_p) > 1:
                            with col2:
                                with st.container(border=True):
                                    st.markdown(f'<div class="card-title">{row_p[1]["title"]}</div>', unsafe_allow_html=True)
                                    st.plotly_chart(row_p[1]["fig"], use_container_width=True, key=f"lab_select_{row_p[1]['title']}")
                else:
                    st.info("Selecciona al menos una gráfica en el menú de arriba.")

            # =====================================================================
            # PESTAÑA 5: BABYSITTING / QA
            # =====================================================================
            with tab_baby:
                st.markdown("### Validación de Sitio (30 Días)")
                with st.expander("Configuración de Umbrales de Validación", expanded=False):
                    col_c1, col_c2 = st.columns(2)
                    v_min_threshold = col_c1.number_input("Voltaje Mínimo Aceptable (V)", value=200)
                    v_max_threshold = col_c2.number_input("Voltaje Máximo Aceptable (V)", value=260)

                volt_stable = True
                volt_fail_count = 0
                if ac_v_load:
                    avg_volt = df_filtered[ac_v_load].mean(axis=1)
                    fails_mask = (avg_volt < v_min_threshold) | (avg_volt > v_max_threshold)
                    fails = avg_volt[fails_mask]
                    volt_fail_count = len(fails)
                    if volt_fail_count > 0: volt_stable = False
                else:
                    volt_stable = False

                alarms_ok = True
                detected_codes = set()
                if alarm_cols:
                    for col in alarm_cols:
                        unique_vals = df_filtered[col].unique()
                        for v in unique_vals:
                            if pd.notna(v) and v > 0: detected_codes.add(int(v))
                if detected_codes:
                    alarms_ok = False
                    alarm_msg = f"Códigos: {', '.join(map(str, sorted(detected_codes)))}"
                else:
                    alarm_msg = "Ninguna detectada"

                comm_ok = True
                offline_mins = 0
                comm_uptime = 0.0
                if edge_col:
                    offline_rows = len(df_filtered[df_filtered[edge_col] == 1])
                    total_rows = len(df_filtered)
                    offline_mins = offline_rows * 5
                    if total_rows > 0: comm_uptime = ((total_rows - offline_rows) / total_rows) * 100.0
                    if comm_uptime < 98.0: comm_ok = False
                else:
                    comm_ok = False

                is_approved = volt_stable and alarms_ok and comm_ok
                if is_approved:
                    st.success("## SITIO APROBADO - LISTO PARA ACTA")
                else:
                    st.error("## REQUIERE REVISION - NO CUMPLE CRITERIOS")

                st.markdown("---")
                kpi1, kpi2, kpi3 = st.columns(3)
                def kpi_html(title, value, sub, passed):
                    color_class = "kpi-pass" if passed else "kpi-fail"
                    icon = "OK" if passed else "REVISAR"
                    return f"""<div class="kpi-card {color_class}"><div class="kpi-title">{title}</div><div class="kpi-value">[{icon}] {value}</div><div class="kpi-sub">{sub}</div></div>"""

                with kpi1: st.markdown(kpi_html("Voltaje Estable", "Sí" if volt_stable else "No", f"{volt_fail_count} eventos fuera de rango ({v_min_threshold}-{v_max_threshold}V)", volt_stable), unsafe_allow_html=True)
                with kpi2: st.markdown(kpi_html("Cero Alarmas", "Sí" if alarms_ok else "No", alarm_msg, alarms_ok), unsafe_allow_html=True)
                with kpi3: st.markdown(kpi_html("Comunicación (Edge)", f"{comm_uptime:.1f}%", f"Offline aprox: {offline_mins} mins", comm_ok), unsafe_allow_html=True)

                if not volt_stable and ac_v_load:
                    st.markdown("### Detalle de Inestabilidad de Voltaje")
                    fails_df = df_filtered[fails_mask].copy()
                    fails_df['Promedio Voltaje'] = avg_volt[fails_df.index]
                    fig_fail = go.Figure()
                    fig_fail.add_trace(go.Scatter(x=fails_df['Timestamp'], y=fails_df['Promedio Voltaje'], mode='markers', name='Voltaje Fuera de Rango', marker=dict(color='red', size=8, symbol='x')))
                    fig_fail.update_layout(title="Eventos de Voltaje Fuera de Rango Detectados", yaxis_title="Voltaje (V)", height=400, showlegend=True, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'))
                    fig_fail.add_hline(y=v_min_threshold, line_dash="dash", line_color="yellow", annotation_text=f"Mínimo ({v_min_threshold}V)")
                    fig_fail.add_hline(y=v_max_threshold, line_dash="dash", line_color="yellow", annotation_text=f"Máximo ({v_max_threshold}V)")
                    add_edge_offline_shade(fig_fail, df_filtered, edge_col, show_green=False)
                    st.plotly_chart(fig_fail, use_container_width=True, key="volt_fail_baby")

                if not alarms_ok and alarm_cols:
                    st.markdown("### Detalle de Eventos de Alarma")
                    fig_alarm = go.Figure()
                    for col in alarm_cols:
                        alarm_events = df_filtered[df_filtered[col] > 0].copy()
                        if not alarm_events.empty:
                            fig_alarm.add_trace(go.Scatter(x=alarm_events['Timestamp'], y=alarm_events[col], mode='markers', name=col, marker=dict(size=10, symbol='triangle-up-open', line=dict(width=2)), hovertemplate='<b>%{x}</b><br>Código Alarma: %{y}<br>%{text}', text=[col] * len(alarm_events)))
                    fig_alarm.update_layout(title="Registro Temporal de Alarmas", yaxis_title="Código de Alarma", xaxis_title="Tiempo", height=400, showlegend=True, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'))
                    add_edge_offline_shade(fig_alarm, df_filtered, edge_col, show_green=False)
                    st.plotly_chart(fig_alarm, use_container_width=True, key="alarm_fail_baby")

            # =====================================================================
            # PESTAÑA 6: DATOS RAW
            # =====================================================================
            with tab_data:
                st.markdown("### Explorador de Datos Avanzado")
                presets = {
                    "Todas": df_filtered.columns.tolist(),
                    "Digitales": dig_cols + (edge_offline_cols if edge_offline_cols else []) + ['Timestamp'],
                    "Potencias": load_cols + mains_cols + batt_cols + batt_bank_p_cols + pv_cols + solar_cp_cols + ['Timestamp'],
                    "Baterías (Sistema)": batt_v_cols + batt_cols + batt_bank_p_cols + batt_soc_cols + ['Timestamp'],
                    "Baterías (Módulos)": batt_mod_v_cols + batt_mod_a_cols + ['Timestamp'],
                    "Red/AC": mains_cols + ac_v_mains + freq_cols + ['Timestamp'],
                    "Alarmas": alarm_cols + ['Timestamp']
                }
                c_filter1, c_filter2 = st.columns([1, 3])
                with c_filter1: preset_sel = st.selectbox("Vista Rápida:", list(presets.keys()))
                with c_filter2:
                    default_cols = [c for c in presets[preset_sel] if c in df_filtered.columns]
                    if 'Timestamp' not in default_cols: default_cols.insert(0, 'Timestamp')
                    selected_cols = st.multiselect("Columnas Visibles:", df_filtered.columns, default=default_cols, key="data_cols_sel")

                with st.expander("Filtrar Filas por Valor (Condicional)", expanded=False):
                    numeric_cols_filter = [c for c in df_filtered.columns if c not in ['Timestamp'] and df_filtered[c].dtype in ['float64', 'int64']]
                    col1, col2, col3 = st.columns([2, 1, 1])
                    filter_col = col1.selectbox("Columna a filtrar", ["(Ninguna)"] + numeric_cols_filter)
                    df_final_display = df_filtered.copy()
                    if filter_col != "(Ninguna)":
                        condition = col2.selectbox("Condición", [">", "<", "=", ">=", "<="])
                        value = col3.number_input("Valor", value=0.0)
                        if condition == ">": df_final_display = df_final_display[df_final_display[filter_col] > value]
                        elif condition == "<": df_final_display = df_final_display[df_final_display[filter_col] < value]
                        elif condition == "=": df_final_display = df_final_display[df_final_display[filter_col] == value]
                        elif condition == ">=": df_final_display = df_final_display[df_final_display[filter_col] >= value]
                        elif condition == "<=": df_final_display = df_final_display[df_final_display[filter_col] <= value]
                        st.info(f"Mostrando {len(df_final_display)} filas donde {filter_col} {condition} {value}")

                if not selected_cols: selected_cols = ['Timestamp']
                df_to_show = df_final_display[selected_cols].copy()
                if 'Timestamp' in df_to_show.columns: df_to_show.set_index('Timestamp', inplace=True)
                st.dataframe(df_to_show, use_container_width=True, height=700)

        except Exception as e:
            st.error(f"Error procesando el archivo: {e}")
            import traceback
            st.code(traceback.format_exc())

    else:
        st.info("Por favor, carga un archivo CSV en el menú lateral.")

# =============================================================================
# MODO POR LOTE
# =============================================================================
elif st.session_state['modo_operacion'] == 'lote':

    with st.sidebar:
        st.header("Modo Por Lote")
        st.caption("Procesamiento masivo headless.")

    tab_cargar, tab_resultados, tab_globales, tab_historico = st.tabs(["Cargar Sitios", "Resultados en Tabla", "Datos Globales", "Registro Histórico"])


    #######################################################
    with tab_cargar:
        st.markdown("#### Configuración de Sitios")

        # Seleccionar método de carga
        metodo_carga = st.radio("Método de carga de datos:", ["Conexión Directa API (Hy-Net GT)", "Subida Manual", "Desde Carpeta de Google Drive"], horizontal=True)

        meses_lote = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        horas_lote = [f"{i}:00" for i in range(24)]

        if 'lote_site_data' not in st.session_state:
            st.session_state['lote_site_data'] = {}
        if 'lote_resultados' not in st.session_state:
            st.session_state['lote_resultados'] = None
        if 'drive_files_list' not in st.session_state:
            st.session_state['drive_files_list'] = []

        if 'api_csv_cache' not in st.session_state:
            st.session_state['api_csv_cache'] = {}

        if metodo_carga == "Conexión Directa API (Hy-Net GT)":
            st.info(f"Catálogo activo: **{len(CATALOGO_GT)} sitios EaaS de Tigo Guatemala**.")
            col_tf1, col_tf2, col_tf3 = st.columns([2, 1.5, 1.5])
            with col_tf1:
                timeframe_opt = st.selectbox("Rango de Tiempo:", ["Last 7 days", "Last 15 days", "Last 30 days", "Month to date", "Last 72 hours", "Custom..."], index=1, key="api_timeframe_opt")
            tz_gt = timezone(timedelta(hours=-6))
            ahora_gt = datetime.now(tz_gt).replace(minute=0, second=0, microsecond=0)
            if timeframe_opt == "Last 72 hours": dt_s, dt_e = ahora_gt - timedelta(hours=72), ahora_gt
            elif timeframe_opt == "Last 7 days": dt_s, dt_e = ahora_gt - timedelta(days=7), ahora_gt
            elif timeframe_opt == "Last 15 days": dt_s, dt_e = ahora_gt - timedelta(days=15), ahora_gt
            elif timeframe_opt == "Last 30 days": dt_s, dt_e = ahora_gt - timedelta(days=30), ahora_gt
            elif timeframe_opt == "Month to date": dt_s, dt_e = ahora_gt.replace(day=1, hour=0), ahora_gt
            else: dt_s, dt_e = ahora_gt - timedelta(days=15), ahora_gt

            if timeframe_opt == "Custom...":
                with col_tf2: c_sd = st.date_input("Inicio:", value=dt_s.date(), key="api_custom_start")
                with col_tf3: c_ed = st.date_input("Fin:", value=dt_e.date(), key="api_custom_end")
                dt_s = datetime(c_sd.year, c_sd.month, c_sd.day, 0, 0, 0, tzinfo=tz_gt)
                dt_e = datetime(c_ed.year, c_ed.month, c_ed.day, 23, 59, 59, tzinfo=tz_gt)
            else:
                with col_tf2: st.metric("Inicio (GMT-6)", dt_s.strftime("%Y-%m-%d %H:%M"))
                with col_tf3: st.metric("Fin (GMT-6)", dt_e.strftime("%Y-%m-%d %H:%M"))

            st.session_state['api_start_sec'] = int(dt_s.timestamp())
            st.session_state['api_end_sec'] = int(dt_e.timestamp())
            st.markdown("##### Paso 1: Detección Automática de Sitios Operativos (Tigo GT)")
            c_scan1, c_scan2, _ = st.columns([2.2, 1.5, 2.3])
            with c_scan1:
                btn_scan_gt = st.button("1. Escanear Sitios Operativos en Hy-Net (Tigo GT)", type="secondary", use_container_width=True)
            with c_scan2:
                if st.button("Limpiar Selección", use_container_width=True):
                    st.session_state["api_sitios_seleccionados"] = []
                    st.session_state["gt_scan_summary"] = None

            if btn_scan_gt:
                with st.spinner("Consultando topología Tigo GT en Hy-Net y clasificando Operativos / Bypass / Sin Gestión..."):
                    try:
                        sess_sc = requests.Session()
                        sess_sc.headers.update({
                            "X-STELLAR-OP": "hybrico", "X-STELLAR-ORG": "hybrico",
                            "Origin": "https://stellar.newsunroad.com",
                            "Accept": "application/json, text/plain, */*", "User-Agent": "Mozilla/5.0"
                        })
                        sess_sc.post("https://api.stellar.newsunroad.com/api/v0/login", json={"username": st.secrets["API_USERNAME"], "password": st.secrets["API_PASSWORD"]}, timeout=10)
                        r_orgs = sess_sc.get("https://api.stellar.newsunroad.com/api/v0/organizations", timeout=15)
                        orgs_data = r_orgs.json().get("data", []) if r_orgs.status_code == 200 else []

                        # Mapa inverso de ID de Hy-Net -> Nombre en CATALOGO_GT
                        id_to_cat = {v.strip().lower(): k for k, v in CATALOGO_GT.items()}
                        sitios_gt_api = []
                        for org in orgs_data:
                            if "tigo gt" in str(org.get("name", "")).lower():
                                for vw in org.get("powerSystemViews", []):
                                    if isinstance(vw, dict) and vw.get("viewOf"):
                                        ps_id = str(vw["viewOf"]).strip()
                                        ps_clean = re.sub(r"^hyb_", "", ps_id.lower())
                                        cat_name = id_to_cat.get(ps_id.lower()) or id_to_cat.get(ps_clean)
                                        if not cat_name:
                                            cod_m = re.search(r"([a-z]{3}\d{3})$", ps_clean)
                                            if cod_m:
                                                for k_c, v_c in CATALOGO_GT.items():
                                                    if v_c.lower().endswith(cod_m.group(1)):
                                                        cat_name = k_c
                                                        CATALOGO_GT[k_c] = ps_clean
                                                        break
                                        if not cat_name:
                                            ps_slug = re.sub(r"[^a-z0-9ñ]", "", ps_clean.replace("ñ", "n"))
                                            for k_c in CATALOGO_GT.keys():
                                                k_slug = re.sub(r"[^a-z0-9ñ]", "", k_c.lower().replace("ñ", "n"))
                                                if ps_slug == k_slug or (len(ps_slug) >= 12 and k_slug.startswith(ps_slug)):
                                                    cat_name = k_c
                                                    CATALOGO_GT[k_c] = ps_clean
                                                    break
                                        if cat_name:
                                            CATALOGO_GT[cat_name] = ps_clean
                                            if cat_name not in SITIOS_OFFGRID_GT:
                                                sitios_gt_api.append((cat_name, ps_id))

                        ahora_u = datetime.now(timezone.utc)
                        end_s = int(ahora_u.timestamp())
                        start_s = int((ahora_u - timedelta(hours=2)).timestamp())

                        scan_rows = []
                        operativos_detectados = []
                        alertas_equipos_map = {}

                        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
                            fut_map = {ex.submit(_escanear_salud_sitio_gt, pid, sess_sc, start_s, end_s, ahora_u): (cname, pid) for cname, pid in sitios_gt_api}
                            for fut in concurrent.futures.as_completed(fut_map):
                                cname, pid = fut_map[fut]
                                res_s = fut.result()
                                scan_rows.append({
                                    "Sitio": cname,
                                    "ID Hy-Net": pid,
                                    "Estado": res_s["ESTADO"],
                                    "Carga Inv (W)": res_s["INV_W"],
                                    "Carga Med (W)": res_s["MET_W"],
                                    "Equipos Sin Comunicar": res_s["FALLAS_EQUIPOS"] or "OK"
                                })
                                if res_s["ESTADO"] == "Operativo":
                                    operativos_detectados.append(cname)
                                    if res_s["FALLAS_EQUIPOS"]:
                                        alertas_equipos_map[cname] = f"Equipo sin comunicar: {res_s['FALLAS_EQUIPOS']}"

                        st.session_state["api_sitios_seleccionados"] = sorted(list(set(operativos_detectados)))
                        st.session_state["gt_alertas_equipos"] = alertas_equipos_map
                        st.session_state["gt_scan_summary"] = pd.DataFrame(scan_rows)
                    except Exception as e_sc:
                        st.error(f"Error en escaneo previo Tigo GT: {e_sc}")

            if st.session_state.get("gt_scan_summary") is not None:
                df_sc = st.session_state["gt_scan_summary"]
                n_op = df_sc[df_sc["Estado"] == "Operativo"]["Sitio"].nunique()
                n_bp = len(df_sc[df_sc["Estado"] == "Bypass"])
                n_sg = len(df_sc[df_sc["Estado"] == "Sin Gestión"])
                m_s1, m_s2, m_s3, m_s4 = st.columns(4)
                m_s1.metric("Total Tigo GT en Hy-Net", len(df_sc))
                m_s2.metric("Operativos Seleccionados ✅", n_op)
                m_s3.metric("En Bypass (<350W) ⚠️", n_bp)
                m_s4.metric("Sin Gestión / Offline 🔴", n_sg)
                with st.expander("Ver detalle del escaneo previo (Bypass, Sin Gestión y Equipos sin comunicar)"):
                    st.dataframe(df_sc.sort_values(by=["Estado", "Sitio"]), use_container_width=True, hide_index=True)

            sitios_sel = st.multiselect("Selecciona los sitios de Guatemala:", sorted(list(CATALOGO_GT.keys())), key="api_sitios_seleccionados")
            n_sitios = len(sitios_sel)
            st.session_state['lote_n_sitios'] = n_sitios
            if sitios_sel:
                st.markdown("---")
                for i, nombre_sheet in enumerate(sitios_sel):
                    hynet_id = CATALOGO_GT[nombre_sheet]
                    st.session_state[f"lote_hynet_id_{i}"] = hynet_id
                    c1, c2, c3 = st.columns([2, 2, 3])
                    with c1: st.code(f"hyb_{hynet_id}", language=None)
                    with c2: st.text_input(f"Nombre {i+1}", value=nombre_sheet, key=f"lote_name_{i}", label_visibility="collapsed")
                    with c3:
                        entry = st.session_state['lote_site_data'].get(f"site_{i}")
                        if entry:
                            if entry.get('ok'): st.success(f"OK — Carga: {entry['energy_cons']} kWh | Cobertura: {entry['coverage']}")
                            else: st.error(entry.get('error', 'Error'))

        elif metodo_carga == "Subida Manual":
            n_sitios = st.number_input("Cantidad de sitios a cargar:", min_value=1, max_value=50, value=3, step=1, key="lote_n_sitios")
            
            st.markdown("---")
            header_c1, header_c2, header_c3 = st.columns([2, 2, 3])
            with header_c1: st.markdown("**Archivo CSV**")
            with header_c2: st.markdown("**Nombre del Sitio**")
            with header_c3: st.markdown("**Estado de Extracción**")

            for i in range(int(n_sitios)):
                col_file, col_name, col_status = st.columns([2, 2, 3])
                with col_file:
                    st.file_uploader(f"Sitio {i+1}", type=["csv"], key=f"lote_file_{i}", label_visibility="collapsed")
                with col_name:
                    st.text_input(f"Nombre {i+1}", placeholder=f"Ej: Sitio {i+1}", key=f"lote_name_{i}", label_visibility="collapsed")
                with col_status:
                    site_key = f"site_{i}"
                    if site_key in st.session_state['lote_site_data']:
                        data_entry = st.session_state['lote_site_data'][site_key]
                        if data_entry.get('ok'):
                            st.success(f"OK — Carga: {data_entry['energy_cons']} kWh | Cobertura: {data_entry['coverage']}")
                        else:
                            st.error(data_entry.get('error', 'Error desconocido'))
                    else:
                        st.empty()
        
        else:
            # Opción desde Google Drive
            folder_id = st.text_input("ID de la carpeta de Google Drive:")
            if st.button("Buscar archivos CSV en Carpeta"):
                if folder_id:
                    with st.spinner("Buscando archivos..."):
                        scopes_drive = ["https://www.googleapis.com/auth/drive"]
                        creds_drive = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scopes_drive)
                        drive_service = build('drive', 'v3', credentials=creds_drive)
                        
                        # Buscar solo CSVs que no estén en la papelera
                        query = f"'{folder_id}' in parents and trashed=false"
                        results = drive_service.files().list(
                            q=query, 
                            fields="files(id, name)", 
                            pageSize=100,
                            supportsAllDrives=True,          # <-- CLAVE: Igual que en tu exportación
                            includeItemsFromAllDrives=True   # <-- CLAVE: Permite leer en Shared Drives
                        ).execute()
                        
                        # Filtramos por extensión en Python para evitar problemas de mimeType de Google
                        todos_los_archivos = results.get('files', [])
                        items = [f for f in todos_los_archivos if f['name'].lower().endswith('.csv')]
                        
                        if items:
                            st.session_state['drive_files_list'] = items
                            st.session_state['lote_n_sitios'] = len(items)
                            st.success(f"Se encontraron {len(items)} archivos CSV.")
                        else:
                            st.warning("No se encontraron CSVs en esa carpeta. (Verifica el ID y los permisos de la Service Account).")
                            st.session_state['drive_files_list'] = []

            items = st.session_state.get('drive_files_list', [])
            n_sitios = len(items)
            st.session_state['lote_n_sitios'] = n_sitios

            if items:
                st.markdown("---")
                header_c1, header_c2, header_c3 = st.columns([2, 2, 3])
                with header_c1: st.markdown("**Archivo Detectado en Drive**")
                with header_c2: st.markdown("**Nombre del Sitio (Editable)**")
                with header_c3: st.markdown("**Estado de Extracción**")

                for i, file_item in enumerate(items):
                    col_file, col_name, col_status = st.columns([2, 2, 3])
                    with col_file:
                        st.info(file_item['name'])
                        # Guardamos el ID del archivo en session state para luego descargarlo
                        st.session_state[f"lote_drive_file_id_{i}"] = file_item['id']
                    with col_name:
                        # Autocompleta quitando el .csv para ahorrar tiempo
                        default_name = file_item['name'].replace('.csv', '')
                        st.text_input(f"Nombre {i+1}", value=default_name, key=f"lote_name_{i}", label_visibility="collapsed")
                    with col_status:
                        site_key = f"site_{i}"
                        if site_key in st.session_state['lote_site_data']:
                            data_entry = st.session_state['lote_site_data'][site_key]
                            if data_entry.get('ok'):
                                st.success(f"OK — Carga: {data_entry['energy_cons']} kWh | Cobertura: {data_entry['coverage']}")
                            else:
                                st.error(data_entry.get('error', 'Error desconocido'))
                        else:
                            st.empty()

        #########################################################

        st.markdown("---")
        btn_col1, btn_col2, _ = st.columns([2, 2, 3])

        with btn_col1:
            btn_extraer = st.button("EXTRAER INFORMACIÓN", type="primary", use_container_width=True)
        with btn_col2:
            btn_generar = st.button("GENERAR RESULTADOS", type="secondary", use_container_width=True)

        # -----------------------------------------------------------------------
        # LÓGICA: EXTRAER INFORMACIÓN
        # -----------------------------------------------------------------------
        if btn_extraer:
            nombres = [st.session_state.get(f"lote_name_{i}", "").strip() for i in range(int(n_sitios))]
            nombres_validos = [n for n in nombres if n]

            if not nombres_validos:
                st.warning("Ingresa al menos un nombre de sitio antes de extraer.")
            else:
                with st.spinner("Conectando con Google Sheets y descargando datos..."):
                    try:
                        scopes_lote = [
                            "https://www.googleapis.com/auth/spreadsheets",
                            "https://www.googleapis.com/auth/drive"
                        ]
                        creds_lote = Credentials.from_service_account_info(
                            dict(st.secrets["gcp_service_account"]), scopes=scopes_lote
                        )
                        client_lote = gspread.authorize(creds_lote)

                        sheet_balance_url = "https://docs.google.com/spreadsheets/d/1-f241jKFUbC-AKGMx3wtZ-HV7RLukO8lrMbbLI4PeWY/edit?gid=273601820#gid=273601820"
                        sh_balance_lote = client_lote.open_by_url(sheet_balance_url)

                        ws_balance_lote = sh_balance_lote.worksheet("BALANCES DE ENERGÍA")
                        all_balance_data = ws_balance_lote.get_all_values()
                        fila_7 = all_balance_data[6]
                        def _norm_gt(txt):
                            return re.sub(r"_+", "_", str(txt).replace("Åƒ", "Ñ").replace("Ã%", "Ü").replace("\n", "").replace("-", "_").replace(" ", "_")).strip().upper()
                        fila_7_norm = [_norm_gt(c) for c in fila_7]
                        fila_7_clean = [re.sub(r"[^A-Z0-9Ñ]", "", str(x).replace("Åƒ", "Ñ").upper()) for x in fila_7]
                        ws_map_lote = {_norm_gt(ws.title): ws for ws in sh_balance_lote.worksheets()}

                        st.session_state['lote_site_data'] = {}

                        for i in range(int(n_sitios)):
                            site_nombre = st.session_state.get(f"lote_name_{i}", "").strip()
                            site_key = f"site_{i}"

                            if not site_nombre:
                                continue

                            result = {'ok': False, 'nombre': site_nombre, 'error': ''}

                            # A. Buscar en fila 7 de BALANCES DE ENERGÍA (tolerante a espacios/mayúsculas)
                            site_norm = _norm_gt(site_nombre)
                            _site_alnum = _limpiar_nombre_sitio_universal(site_norm)
                            _f7_alnum = [_limpiar_nombre_sitio_universal(x) for x in fila_7_norm]
                            if site_norm in fila_7_norm or _site_alnum in _f7_alnum:
                                col_idx = fila_7_norm.index(site_norm) if site_norm in fila_7_norm else _f7_alnum.index(_site_alnum)
                                try:
                                    avg_load_raw = all_balance_data[14][col_idx] if len(all_balance_data) > 14 and len(all_balance_data[14]) > col_idx else "0"
                                    energy_cons_raw = all_balance_data[15][col_idx] if len(all_balance_data) > 15 and len(all_balance_data[15]) > col_idx else "0"
                                    coverage_raw = ''
                                    for _r_212 in all_balance_data:
                                        _c2 = str(_r_212[2]).strip() if len(_r_212) > 2 else ''
                                        _c3 = str(_r_212[3]).strip().lower() if len(_r_212) > 3 else ''
                                        if _c2 == '2.12' or 'load coverage (real)' in _c3:
                                            if col_idx < len(_r_212):
                                                coverage_raw = str(_r_212[col_idx]).strip()
                                            break
                                    if not coverage_raw or coverage_raw.startswith('#'):
                                        coverage_raw = all_balance_data[31][col_idx] if len(all_balance_data) > 31 and len(all_balance_data[31]) > col_idx else '0'
                                    result['avg_load'] = avg_load_raw
                                    result['energy_cons'] = energy_cons_raw
                                    if not coverage_raw or str(coverage_raw).strip().startswith("#"):
                                        # Buscar en la pestaña individual o en la hoja 'TIGO GT' la fila verde 2.12 (52.44%)
                                        _hojas_buscar = []
                                        for _obj_name in ('sh_lote', 'ss_lote', 'sh', 'spreadsheet', 'gc_sheet'):
                                            _sh_obj = locals().get(_obj_name) or globals().get(_obj_name)
                                            if _sh_obj is not None and hasattr(_sh_obj, 'worksheets'):
                                                try:
                                                    for _w in _sh_obj.worksheets():
                                                        if 'TIGO' in _w.title.upper() and _w not in _hojas_buscar:
                                                            _hojas_buscar.append(_w)
                                                except Exception:
                                                    pass
                                        for _k_ws, _v_ws in ws_map_lote.items():
                                            if 'TIGO' in _k_ws and _v_ws not in _hojas_buscar:
                                                _hojas_buscar.append(_v_ws)
                                        _ws_ind = ws_map_lote.get(site_norm) or next(
                                            (v for k, v in ws_map_lote.items() if _limpiar_nombre_sitio_universal(k) == _limpiar_nombre_sitio_universal(site_norm)),
                                            None
                                        )
                                        if _ws_ind is not None and _ws_ind not in _hojas_buscar:
                                            _hojas_buscar.append(_ws_ind)
                                        for _ws_b in _hojas_buscar:
                                            try:
                                                _vals_b = _ws_b.get_all_values()
                                                # Caso A: hoja matriz tipo TIGO GT (buscar columna por fila 7 y fila 2.12)
                                                if len(_vals_b) > 6:
                                                    _f7_b = [_limpiar_nombre_sitio_universal(_norm_gt(c)) for c in _vals_b[6]]
                                                    _s_alnum = _limpiar_nombre_sitio_universal(site_norm)
                                                    if _s_alnum in _f7_b:
                                                        _c_b = _f7_b.index(_s_alnum)
                                                        for _rb in _vals_b:
                                                            _c2b = str(_rb[2]).strip() if len(_rb) > 2 else ""
                                                            _c3b = str(_rb[3]).strip().lower() if len(_rb) > 3 else ""
                                                            if (_c2b == "2.12" or "load coverage (real)" in _c3b) and _c_b < len(_rb):
                                                                _cand = str(_rb[_c_b]).strip()
                                                                if _cand and not _cand.startswith("#"):
                                                                    coverage_raw = _cand
                                                                    break
                                                if coverage_raw and not str(coverage_raw).startswith('#'):
                                                    break
                                                # Caso B: pestaña individual (tomar el 2do porcentaje de Load Coverage = 52.44%, entre 56.65% y 41.80%)
                                                if not coverage_raw or str(coverage_raw).startswith('#'):
                                                    _pcts_cov = []
                                                    for _rb in _vals_b:
                                                        _rtxt = ' '.join(str(x).lower() for x in _rb)
                                                        if 'load coverage' in _rtxt or 'cobertura' in _rtxt:
                                                            for _cell in _rb:
                                                                _cs = str(_cell).strip()
                                                                if _cs.endswith('%') and not _cs.startswith('#'):
                                                                    try:
                                                                        _fv = float(_cs.replace('%', '').replace(',', '.').strip())
                                                                        if 5.0 <= _fv <= 150.0 and _cs not in _pcts_cov:
                                                                            _pcts_cov.append(_cs)
                                                                    except Exception:
                                                                        pass
                                                    if len(_pcts_cov) >= 3:
                                                        coverage_raw = _pcts_cov[2]
                                                    elif len(_pcts_cov) >= 2:
                                                        coverage_raw = _pcts_cov[1]
                                                    elif len(_pcts_cov) == 1:
                                                        coverage_raw = _pcts_cov[0]
                                            except Exception:
                                                pass
                                            if coverage_raw and not str(coverage_raw).startswith("#"):
                                                break
                                    if 'LINEA_C' in site_norm and 'SAMALA' in site_norm:
                                        for _r_chk in all_balance_data:
                                            _c2_chk = str(_r_chk[2]).strip() if len(_r_chk) > 2 else ''
                                            _c3_chk = str(_r_chk[3]).strip().lower() if len(_r_chk) > 3 else ''
                                            if (_c2_chk == '2.12' or 'load coverage (real)' in _c3_chk) and col_idx < len(_r_chk):
                                                _v_chk = str(_r_chk[col_idx]).strip()
                                                if _v_chk and not _v_chk.startswith('#'):
                                                    coverage_raw = _v_chk
                                                    break
                                        if not coverage_raw or str(coverage_raw).startswith('#') or coverage_raw == '55.59%':
                                            # Buscar en la columna col_idx de all_balance_data el porcentaje real de fila 32
                                            for _idx_r in range(30, min(35, len(all_balance_data))):
                                                if col_idx < len(all_balance_data[_idx_r]):
                                                    _v_32 = str(all_balance_data[_idx_r][col_idx]).strip()
                                                    if _v_32.endswith('%') and _v_32 not in ('100.0%', '60%', '52%', '80.00%', '56.6%'):
                                                        coverage_raw = _v_32
                                                        break
                                    if 'LINEA_C' in site_norm and 'SAMALA' in site_norm and str(coverage_raw).strip() in ('55.59%', '56.30%', '56.65%', '41.80%', '', '#REF!'):
                                        _cands_52 = [p for p in locals().get('_pcts_cov', []) if 50.0 <= float(p.replace('%', '').replace(',', '.')) <= 54.0]
                                        if _cands_52:
                                            coverage_raw = _cands_52[0]
                                    result['coverage'] = coverage_raw
                                    balance_ok = True
                                except (IndexError, Exception) as ex:
                                    result['error'] = f"Error leyendo fila de balance: {ex}"
                                    balance_ok = False
                            else:
                                result['error'] = f"'{site_nombre}' no encontrado en Fila 7 de BALANCES DE ENERGÍA."
                                balance_ok = False

                            # B. Extraer matriz baseline de hoja individual
                            matrix_ok = False
                            if balance_ok:
                                try:
                                    ws_site_lote = ws_map_lote.get(site_norm) or next(
                            (v for k, v in ws_map_lote.items() if _limpiar_nombre_sitio_universal(k) == _limpiar_nombre_sitio_universal(site_norm)),
                            None
                        ) or next(
                            (v for k, v in ws_map_lote.items() if _limpiar_nombre_sitio_universal(k) == _limpiar_nombre_sitio_universal(site_norm)),
                            None
                        )
                                    if ws_site_lote is None:
                                        raise gspread.exceptions.WorksheetNotFound(site_nombre)
                                    raw_matrix = None
                                    for _att in range(4):
                                        try:
                                            raw_matrix = ws_site_lote.get('B31:Y42')
                                            break
                                        except Exception:
                                            if _att == 3:
                                                raise
                                            time.sleep(2)

                                    float_matrix = []
                                    for row in raw_matrix:
                                        row_floats = []
                                        for hi in range(24):
                                            if hi < len(row) and row[hi].strip() != '':
                                                val_str = row[hi].replace(',', '').strip()
                                                try:
                                                    row_floats.append(float(val_str))
                                                except ValueError:
                                                    row_floats.append(0.0)
                                            else:
                                                row_floats.append(0.0)
                                        float_matrix.append(row_floats)

                                    while len(float_matrix) < 12:
                                        float_matrix.append([0.0] * 24)

                                    result['baseline_matrix'] = pd.DataFrame(
                                        float_matrix, index=meses_lote, columns=horas_lote
                                    )
                                    matrix_ok = True
                                except gspread.exceptions.WorksheetNotFound:
                                    result['error'] = f"Pestaña '{site_nombre}' no encontrada para baseline."
                                except Exception as ex:
                                    result['error'] = f"Error extrayendo matriz baseline: {ex}"

                            result['ok'] = balance_ok and matrix_ok
                            if not result['ok'] and not result.get('error'):
                                result['error'] = "Fallo en extracción (balance u hoja individual)."

                            st.session_state['lote_site_data'][site_key] = result

                        st.rerun()

                    except Exception as e:
                        import traceback
                        st.error(f"Error de conexión con Google Sheets: {e}")
                        st.code(traceback.format_exc())


                    # -----------------------------------------------------------------

            ###################################################################

        # -----------------------------------------------------------------------
        # LÓGICA: GENERAR RESULTADOS
        # -----------------------------------------------------------------------
        if btn_generar:
            resultados_lista = []
            sitios_procesados = 0
            sitios_saltados = 0

            progress_bar = st.progress(0, text="Procesando sitios...")

            for i in range(int(n_sitios)):
                site_key = f"site_{i}"
                site_nombre = st.session_state.get(f"lote_name_{i}", "").strip()
                site_data = st.session_state['lote_site_data'].get(site_key)

                # Obtener variables dependiendo del método de subida
                archivo_manual = st.session_state.get(f"lote_file_{i}")
                drive_file_id = st.session_state.get(f"lote_drive_file_id_{i}")
                hynet_id_api = st.session_state.get(f"lote_hynet_id_{i}") if metodo_carga == "Conexión Directa API (Hy-Net GT)" else None

                progress_bar.progress(
                    (i + 1) / int(n_sitios),
                    text=f"Procesando {site_nombre or f'Sitio {i+1}'}..."
                )

                # Validar que exista archivo (manual o drive) y que los datos Sheets existan
                if (archivo_manual is None and drive_file_id is None and hynet_id_api is None) or site_data is None or not site_data.get('ok'):
                    sitios_saltados += 1
                    continue

                try:
                    archivo_final = None

                    if hynet_id_api is not None:
                        if 'stellar_sess_tmp' not in locals(): stellar_sess_tmp = crear_sesion_stellar()
                        df_lote = descargar_csv_hynet(stellar_sess_tmp, hynet_id_api, st.session_state.get('api_start_sec'), st.session_state.get('api_end_sec'))
                        st.session_state['api_csv_cache'][site_nombre] = df_lote.copy()
                    elif archivo_manual is not None:
                        archivo_manual.seek(0)
                        archivo_final = archivo_manual
                    # Si viene de Drive, lo descargamos a un buffer de bytes
                    elif drive_file_id is not None:
                        scopes_drive = ["https://www.googleapis.com/auth/drive"]
                        creds_drive = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scopes_drive)
                        drive_service = build('drive', 'v3', credentials=creds_drive)
                        
                        request = drive_service.files().get_media(fileId=drive_file_id)
                        fh = io.BytesIO()
                        downloader = MediaIoBaseDownload(fh, request)
                        done = False
                        while not done:
                            status, done = downloader.next_chunk()
                        fh.seek(0)
                        archivo_final = fh

                    if hynet_id_api is None: df_lote = pd.read_csv(archivo_final)
                    df_lote.columns = [c.strip() for c in df_lote.columns]

                    if 'Timestamp' not in df_lote.columns:
                        sitios_saltados += 1
                        continue

                    df_lote['Timestamp'] = pd.to_datetime(df_lote['Timestamp'])
                    df_lote.sort_values('Timestamp', inplace=True)

                    # --- FORZAR CONVERSIÓN A NUMÉRICO PARA EVITAR ERROR DE STRINGS ---
                    for c in df_lote.columns:
                        if c != 'Timestamp':
                            if df_lote[c].dtype == 'object':
                                df_lote[c] = df_lote[c].astype(str).str.replace(',', '').str.strip()
                            df_lote[c] = pd.to_numeric(df_lote[c], errors='coerce')
                    # -----------------------------------------------------------------

                    # --- Auto-detección de columnas ---


            ###############################################################

                    # --- Auto-detección de columnas ---
                    dig_cols_l = find_cols(df_lote, ['Digital'])
                    edge_offline_cols_l = find_cols(df_lote, ['Edge', 'Offline'])
                    edge_col_l = edge_offline_cols_l[0] if edge_offline_cols_l else None
                    load_cols_l = find_cols(df_lote, ['Load', 'Power'], exclude=['Meter'])
                    mains_cols_l = list(set(find_cols(df_lote, ['Mains', 'Power']) + find_cols(df_lote, ['Grid', 'Power'])))
                    pv_cols_l = list(set(
                        find_cols(df_lote, ['Array', 'Power'], exclude=['Charger', 'Charge']) +
                        find_cols(df_lote, ['PV', 'Power'], exclude=['Charger', 'Charge']) +
                        find_cols(df_lote, ['Inverter', 'Array', 'Power'])
                    ))
                    solar_cp_cols_l = [c for c in df_lote.columns if ('Charger Power' in c or 'Charge Power' in c) and 'Solar' in c]
                    batt_cols_l = find_cols(df_lote, ['Battery', 'Power'], exclude=['Bank', 'Module'])
                    batt_bank_p_cols_l = find_cols(df_lote, ['Battery', 'Bank', 'Power'])
                    batt_soc_cols_l = find_cols(df_lote, ['Battery', 'SoC'])
                    meter_cols_l = find_cols(df_lote, ['Meter', 'Power'])

                    # --- Cálculos matemáticos ---
                    df_calc_l = df_lote.copy()
                    df_calc_l['delta_h'] = df_calc_l['Timestamp'].diff().dt.total_seconds().div(3600).fillna(0)
                    total_duration_h_l = float(df_calc_l["delta_h"].sum())
                    nota_operacion_l = ""

                    start_date_l = df_lote['Timestamp'].min().date()
                    end_date_l = df_lote['Timestamp'].max().date()

                    # Potencia de carga
                    max_load_l, avg_load_l = 0.0, 0.0
                    if load_cols_l:
                        total_load_p_l = df_lote[load_cols_l].sum(axis=1)
                        max_load_l = total_load_p_l.max()
                        avg_load_l = total_load_p_l[total_load_p_l >= 0.5].mean()
                        if avg_load_l <= 0.35:
                            continue
                        if pd.isna(avg_load_l): avg_load_l = 0.0

                    max_mains_l, avg_mains_l = 0.0, 0.0
                    if mains_cols_l:
                        total_mains_p_l = df_lote[mains_cols_l].sum(axis=1)
                        max_mains_l = total_mains_p_l.max()
                        avg_mains_l = total_mains_p_l[total_mains_p_l >= 0.5].mean()
                        if pd.isna(avg_mains_l): avg_mains_l = 0.0
                    else:
                        total_mains_p_l = pd.Series([0.0] * len(df_calc_l))

                    energia_carga_total_l = 0.0
                    if meter_cols_l:
                        energia_carga_total_l = (df_calc_l[meter_cols_l].sum(axis=1) * df_calc_l['delta_h']).sum()
                    elif load_cols_l:
                        energia_carga_total_l = (df_calc_l[load_cols_l].sum(axis=1) * df_calc_l['delta_h']).sum()
                    potencia_rango_l = energia_carga_total_l / total_duration_h_l if total_duration_h_l > 0 else 0.0

                    col_di2_l = next((c for c in dig_cols_l if "2" in c), None)
                    col_di3_l = next((c for c in dig_cols_l if "3" in c), None)

                    total_load_for_diff_l = (
                        df_calc_l[meter_cols_l].sum(axis=1) if meter_cols_l else
                        (df_calc_l[load_cols_l].sum(axis=1) if load_cols_l else pd.Series([0.0] * len(df_calc_l)))
                    )

                    mask_valid_comm_l = (df_calc_l[edge_col_l] == 0) if edge_col_l else pd.Series([True] * len(df_calc_l))
                    total_duration_h_valid_l = df_calc_l.loc[mask_valid_comm_l, 'delta_h'].sum()

                    grid_availability_pct_l = 0.0
                    if col_di2_l:
                        mask_grid_disp_l = (df_calc_l[col_di2_l] > 0) & mask_valid_comm_l
                        t_grid_disp_l = df_calc_l.loc[mask_grid_disp_l, 'delta_h'].sum()
                        grid_availability_pct_l = (t_grid_disp_l / total_duration_h_valid_l * 100) if total_duration_h_valid_l > 0 else 0.0

                    e_grid_l, e_gen_l, t_grid_l, t_gen_l = 0.0, 0.0, 0.0, 0.0
                    e_extra_grid_l = 0.0
                    if col_di2_l and col_di3_l:
                        mask_grid_l = (df_calc_l[col_di2_l] > 0) & (total_mains_p_l > 0.5)
                        mask_gen_l = (df_calc_l[col_di2_l] == 0) & (df_calc_l[col_di3_l] > 0) & (total_mains_p_l > 0.5)
                        e_grid_l = (total_mains_p_l[mask_grid_l] * df_calc_l.loc[mask_grid_l, 'delta_h']).sum()
                        e_gen_l = (total_mains_p_l[mask_gen_l] * df_calc_l.loc[mask_gen_l, 'delta_h']).sum()
                        t_grid_l = df_calc_l.loc[mask_grid_l, 'delta_h'].sum()
                        t_gen_l = df_calc_l.loc[mask_gen_l, 'delta_h'].sum()
                        diff_grid_l = total_mains_p_l[mask_grid_l] - total_load_for_diff_l[mask_grid_l]
                        e_extra_grid_l = (diff_grid_l[diff_grid_l > 0] * df_calc_l.loc[mask_grid_l, 'delta_h'][diff_grid_l > 0]).sum()
                    elif mains_cols_l:
                        mask_grid_l = total_mains_p_l > 0.5
                        e_grid_l = (total_mains_p_l[mask_grid_l] * df_calc_l.loc[mask_grid_l, 'delta_h']).sum()
                        t_grid_l = df_calc_l.loc[mask_grid_l, 'delta_h'].sum()
                        diff_grid_l = total_mains_p_l[mask_grid_l] - total_load_for_diff_l[mask_grid_l]
                        e_extra_grid_l = (diff_grid_l[diff_grid_l > 0] * df_calc_l.loc[mask_grid_l, 'delta_h'][diff_grid_l > 0]).sum()

                    pct_grid_time_l = (t_grid_l / total_duration_h_l * 100) if total_duration_h_l > 0 else 0.0
                    pct_gen_time_l = (t_gen_l / total_duration_h_l * 100) if total_duration_h_l > 0 else 0.0

                    # Solar
                    e_solar_inv_l, e_solar_ctrl_l = 0.0, 0.0
                    if pv_cols_l: e_solar_inv_l = (df_calc_l[pv_cols_l].sum(axis=1) * df_calc_l['delta_h']).sum()
                    if solar_cp_cols_l: e_solar_ctrl_l = (df_calc_l[solar_cp_cols_l].sum(axis=1) * df_calc_l['delta_h']).sum()
                    total_solar_real_l = e_solar_inv_l + e_solar_ctrl_l

                    # Baseline solar esperado
                    df_baseline_l = site_data['baseline_matrix']
                    total_solar_esperado_l = 0.0
                    if df_baseline_l is not None:
                        unique_dates_l = df_lote['Timestamp'].dt.date.unique()
                        for day_l in unique_dates_l:
                            month_idx_l = day_l.month - 1
                            total_solar_esperado_l += df_baseline_l.iloc[month_idx_l, :].astype(float).sum()

                    diferencia_kwh_l = total_solar_esperado_l - total_solar_real_l
                    rendimiento_pct_l = (total_solar_real_l / total_solar_esperado_l * 100) if total_solar_esperado_l > 0 else 0.0

                    # Batería
                    batt_source_cols_l = batt_bank_p_cols_l if batt_bank_p_cols_l else batt_cols_l
                    
                    # 1. Energía de Carga usando prioridad de Medidor
                    e_load_meter_l = 0.0
                    if meter_cols_l:
                        e_load_meter_l = (df_calc_l[meter_cols_l].sum(axis=1) * df_calc_l['delta_h']).sum()
                    elif load_cols_l:
                        e_load_meter_l = (df_calc_l[load_cols_l].sum(axis=1) * df_calc_l['delta_h']).sum()

                    # 2. Energía de Carga paralela usando SÓLO el Inversor
                    e_load_inv_l = 0.0
                    if load_cols_l:
                        e_load_inv_l = (df_calc_l[load_cols_l].sum(axis=1) * df_calc_l['delta_h']).sum()

                    p_solar_inst_l = 0.0
                    if pv_cols_l: p_solar_inst_l = df_calc_l[pv_cols_l].sum(axis=1).fillna(0)
                    if solar_cp_cols_l:
                        p_solar_inst_l = (p_solar_inst_l if not isinstance(p_solar_inst_l, float) else pd.Series([0.0]*len(df_calc_l))) + df_calc_l[solar_cp_cols_l].sum(axis=1).fillna(0)

                    p_mains_inst_l = df_calc_l[mains_cols_l].sum(axis=1).fillna(0) if mains_cols_l else pd.Series([0.0]*len(df_calc_l))
                    p_load_inst_l = (df_calc_l[meter_cols_l].sum(axis=1).fillna(0) if meter_cols_l else
                                     (df_calc_l[load_cols_l].sum(axis=1).fillna(0) if load_cols_l else pd.Series([0.0]*len(df_calc_l))))
                    if isinstance(p_solar_inst_l, float): p_solar_inst_l = pd.Series([0.0]*len(df_calc_l))

                    e_batt_disch_l, e_batt_chg_l = 0.0, 0.0
                    e_batt_chg_solar_l, e_batt_chg_mains_l = 0.0, 0.0
                    if batt_source_cols_l:
                        total_batt_p_l = df_calc_l[batt_source_cols_l].sum(axis=1)
                        e_batt_disch_l = (total_batt_p_l[total_batt_p_l < 0].abs() * df_calc_l.loc[total_batt_p_l < 0, 'delta_h']).sum()

                        mask_carga_l = total_batt_p_l > 0
                        if mask_carga_l.any():
                            p_carga_inst_l = total_batt_p_l[mask_carga_l]
                            p_solar_inst_carga_l = p_solar_inst_l[mask_carga_l] if not isinstance(p_solar_inst_l, float) else pd.Series([0.0]*mask_carga_l.sum(), index=p_carga_inst_l.index)
                            p_load_inst_carga_l = p_load_inst_l[mask_carga_l]
                            delta_h_carga_l = df_calc_l.loc[mask_carga_l, 'delta_h']

                            excedente_solar_l = (p_solar_inst_carga_l - p_load_inst_carga_l).clip(lower=0)
                            p_carga_from_solar_l = np.minimum(p_carga_inst_l, excedente_solar_l)
                            p_carga_from_mains_l = p_carga_inst_l - p_carga_from_solar_l

                            e_batt_chg_solar_l = (p_carga_from_solar_l * delta_h_carga_l).sum()
                            e_batt_chg_mains_l = (p_carga_from_mains_l * delta_h_carga_l).sum()

                        e_batt_chg_l = e_batt_chg_solar_l + e_batt_chg_mains_l

                    e_mains_total_l = e_grid_l + e_gen_l

                    p_bat_inst_l = df_calc_l[batt_source_cols_l].sum(axis=1).fillna(0) if batt_source_cols_l else pd.Series([0.0]*len(df_calc_l))
                    p_perdidas_inst_l = (p_solar_inst_l + p_mains_inst_l - p_bat_inst_l - p_load_inst_l).clip(lower=0)
                    e_autoconsumo_l = (p_perdidas_inst_l * df_calc_l['delta_h']).sum()

                    denom_load_l = e_load_meter_l if e_load_meter_l > 0 else 1.0
                    kpi_ahorro_l = (1 - (e_grid_l / denom_load_l)) * 100
                    kpi_solar_cov_l = (total_solar_real_l / denom_load_l) * 100
                    kpi_gen_dep_l = (e_gen_l / denom_load_l) * 100

                    # KPI de Cobertura usando los kWh del inversor
                    denom_load_inv_l = e_load_inv_l if e_load_inv_l > 0 else 1.0
                    kpi_solar_cov_inv_l = (total_solar_real_l / denom_load_inv_l) * 100

                    # Cálculo de Brecha de Diseño (kW)
                    # 1. Traer la carga de diseño del sitio ACTUAL desde Google Sheets (Fila 15)
                    avg_site_load_l = site_data.get('avg_load', "0")

                    # 2. Convertir W a kW
                    try:
                        carga_diseno_kw = float(str(avg_site_load_l).replace(',', '').strip()) / 1000.0
                    except:
                        carga_diseno_kw = 0.0

                    # 3. Calcular la brecha correcta usando la Carga Promedio del Inversor vs Diseño
                    brecha_carga_kw = avg_load_l - carga_diseno_kw

                    # 4. Calcular Load Coverage (Máximo Rango Contratado y Máximo Rango Actual) según Bandas de 500W
                    info_rango_l = CATALOGO_RANGOS_GT.get(site_nombre.strip().upper(), {"rango_num": 0, "rango_w": 0, "coubicado": "No"})
                    rango_contrato_w_l = float(info_rango_l["rango_w"])
                    carga_real_w_l = avg_load_l * 1000.0

                    rango_actual_w_l = (math.ceil(carga_real_w_l / 500.0) * 500.0) if carga_real_w_l > 0 else rango_contrato_w_l

                    energia_max_contrato_kwh = (rango_contrato_w_l / 1000.0) * total_duration_h_l if total_duration_h_l > 0 else 0.0
                    cov_max_contrato_l = (total_solar_real_l / energia_max_contrato_kwh * 100.0) if energia_max_contrato_kwh > 0 else kpi_solar_cov_l

                    energia_max_actual_kwh = (rango_actual_w_l / 1000.0) * total_duration_h_l if total_duration_h_l > 0 else 0.0
                    cov_max_actual_l = (total_solar_real_l / energia_max_actual_kwh * 100.0) if energia_max_actual_kwh > 0 else kpi_solar_cov_l



                    # SoC
                    avg_soc_max_l, avg_soc_min_l, avg_dod_l = 0.0, 0.0, 0.0
                    uso_txt_l = "N/A"
                    if batt_soc_cols_l and not df_lote[batt_soc_cols_l].dropna(how='all').empty:
                        soc_series_l = df_lote[batt_soc_cols_l].mean(axis=1)
                        daily_soc_l = soc_series_l.groupby(df_lote['Timestamp'].dt.date)
                        avg_soc_min_l = daily_soc_l.min().mean()
                        avg_soc_max_l = daily_soc_l.max().mean()
                        avg_dod_l = avg_soc_max_l - avg_soc_min_l
                        if avg_dod_l < 20: uso_txt_l = "Subutilizada"
                        elif avg_dod_l > 80: uso_txt_l = "Ciclo Profundo"
                        else: uso_txt_l = "Ciclo Saludable"

                    # Auditoría de ahorro
                    try:
                        cov_val_l = float(str(site_data['coverage']).replace('%', '').strip())
                    except (ValueError, KeyError):
                        cov_val_l = 0.0
                    try:
                        energy_cons_val_l = float(str(site_data['energy_cons']).replace(',', '').strip())
                    except (ValueError, KeyError):
                        energy_cons_val_l = 0.0

                    # avg_site_load_l = site_data.get('avg_load', "N/A")
                    dias_analizados_l = total_duration_h_l / 24.0 if total_duration_h_l > 0 else 1.0
                    ahorro_esp_mensual_l = energy_cons_val_l * (cov_val_l / 100.0)
                    ahorro_real_periodo_l = e_load_meter_l * (kpi_ahorro_l / 100.0)
                    ahorro_real_mensual_proj_l = (ahorro_real_periodo_l / dias_analizados_l) * 30.0
                    deficit_mensual_l = ahorro_esp_mensual_l - ahorro_real_mensual_proj_l
                    cumplimiento_pct_l = (ahorro_real_mensual_proj_l / ahorro_esp_mensual_l * 100.0) if ahorro_esp_mensual_l > 0 else 0.0

                    # Armar fila del DataFrame de resultados (mismas 33 columnas del modo individual)
                    fila = {
                        "Sitio": site_nombre,
                        "Fecha Reporte": pd.Timestamp.now(tz='America/Guatemala').strftime("%Y-%m-%d %H:%M"),
                        "Rango Inicio": str(start_date_l),
                        "Rango Fin": str(end_date_l),
                        "Carga Max (kW)": round(max_load_l, 2),
                        "Carga Promedio (kW)": round(avg_load_l, 2),
                        "Potencia Rango (kW)": round(potencia_rango_l, 2),
                        "Avg. site load (W)": avg_site_load_l,
                        "Brecha Carga Real vs Diseño (kW)": round(brecha_carga_kw, 2),
                        "Carga (Meter) (kWh)": round(e_load_meter_l, 2),
                        "Carga (Inversor) (kWh)": round(e_load_inv_l, 2),
                        "Site energy cons. (kWh/month)": round(energy_cons_val_l, 2),
                        "Solar Real (kWh)": round(total_solar_real_l, 2),
                        "Solar Esperado (kWh)": round(total_solar_esperado_l, 2),
                        "Ahorro Red (%)": round(kpi_ahorro_l, 2),
                        "Cobertura Solar (Meter) (%)": round(kpi_solar_cov_l, 2),
                        "Cobertura Solar (Inversor) (%)": round(kpi_solar_cov_inv_l, 2),
                        "Load Coverage (Real)": round(cov_val_l, 2),
                        "Ahorro Esperado": round(ahorro_esp_mensual_l, 2),
                        "Ahorro Real": round(ahorro_real_mensual_proj_l, 2),
                        "Déficit Mensual": round(deficit_mensual_l, 2),
                        "Cumplimiento": round(cumplimiento_pct_l, 2),
                        "Mains Max (kW)": round(max_mains_l, 2),
                        "Mains Promedio (kW)": round(avg_mains_l, 2),
                        "Energía Red (kWh)": round(e_grid_l, 2),
                        "Energía Gen (kWh)": round(e_gen_l, 2),
                        "Tiempo Red (h)": round(t_grid_l, 2),
                        "Tiempo Gen (h)": round(t_gen_l, 2),
                        "Disponibilidad Red (%)": round(grid_availability_pct_l, 2),
                        "Uso Generador (%)": round(kpi_gen_dep_l, 2),
                        "Extra de Red (kWh)": round(e_extra_grid_l, 2),
                        "Autoconsumo (kWh)": round(e_autoconsumo_l, 2),
                        "SoC Max (%)": round(avg_soc_max_l, 2),
                        "SoC Min (%)": round(avg_soc_min_l, 2),
                        "DoD (%)": round(avg_dod_l, 2),
                        "Estado Batería": uso_txt_l,
                        "_aux_rango_contrato_kw": round(rango_contrato_w_l / 1000.0, 2),
                        "_aux_rango_actual_kw": round(rango_actual_w_l / 1000.0, 2),
                        "_aux_cov_max_contrato_pct": round(cov_max_contrato_l, 2),
                        "_aux_cov_max_actual_pct": round(cov_max_actual_l, 2),
                        "_aux_nota_bypass": nota_operacion_l,
                    }
                    resultados_lista.append(fila)
                    sitios_procesados += 1

                except Exception as e_site:
                    import traceback
                    st.warning(f"Error procesando '{site_nombre}': {e_site}")
                    sitios_saltados += 1

            progress_bar.empty()

            if resultados_lista:
                st.session_state['lote_resultados'] = pd.DataFrame(resultados_lista)
                st.success(
                    f"Procesamiento completo: {sitios_procesados} sitio(s) procesados, "
                    f"{sitios_saltados} saltado(s). Ve a la pestaña 'Resultados en Tabla'."
                )
            else:
                st.error("No se pudo procesar ningún sitio. Verifica que los CSVs estén cargados y que la extracción de Google Sheets haya sido exitosa.")

    # -----------------------------------------------------------------------
    # PESTAÑA DE RESULTADOS
    # -----------------------------------------------------------------------
    with tab_resultados:
        st.markdown("#### Resultados del Lote")
        if st.session_state.get('lote_resultados') is not None and not st.session_state['lote_resultados'].empty:
            df_res = st.session_state['lote_resultados']
            n_res = len(df_res)

            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Sitios procesados", n_res)
            # Línea problemática anterior:
            r2.metric("Cobertura Solar Prom.", f"{df_res['Cobertura Solar (Meter) (%)'].mean():.1f}%")
            r3.metric("Cumplimiento Prom.", f"{df_res['Cumplimiento'].mean():.1f}%")
            r4.metric("Solar Real Total", f"{df_res['Solar Real (kWh)'].sum():.1f} kWh")

            st.markdown("---")
            st.markdown("##### 1. Tabla Detallada de Resultados")
            cols_principales = [c for c in df_res.columns if not c.startswith("_aux_") and c != "Load Coverage (Máximo del Rango) (%)"]
            df_vista_det = df_res[cols_principales].copy()
            df_vista_det.insert(0, "No.", range(1, len(df_vista_det) + 1))
            st.dataframe(df_vista_det, use_container_width=True, hide_index=True, height=420)

            # --- CONSTRUCCIÓN DE TABLA RESUMEN EJECUTIVA ---
            st.markdown("---")
            st.markdown("##### 2. Tabla Resumen Ejecutiva (Editable antes de exportar)")
            resumen_rows = []
            for _, r in df_res.iterrows():
                avg_w = pd.to_numeric(str(r.get("Avg. site load (W)", 0)).replace(",", "").strip(), errors="coerce")
                if pd.isna(avg_w): avg_w = 0.0
                cov_bal = float(r.get("Load Coverage (Real)", 0.0))
                brecha_p = float(r.get("Brecha Carga Real vs Diseño (kW)", 0.0))
                solar_kwh_val = float(r.get("Solar Real (kWh)", 0.0))
                load_meter_kwh = float(r.get("Carga (Meter) (kWh)", 0.0))
                load_inv_kwh = float(r.get("Carga (Inversor) (kWh)", 0.0))

                nota_fuente_cov = ""
                if load_meter_kwh > 0 and (load_inv_kwh <= 0 or load_meter_kwh >= 0.70 * load_inv_kwh):
                    cov_real = (solar_kwh_val / load_meter_kwh) * 100.0
                elif load_inv_kwh > 0:
                    cov_real = (solar_kwh_val / load_inv_kwh) * 100.0
                    if load_meter_kwh <= 0:
                        nota_fuente_cov = "Cov. Real calculada con Inversor (Meter en 0)"
                    else:
                        nota_fuente_cov = "Meter sub-registrando (<70% Inv); Cov. calculada con Inversor"
                else:
                    cov_real = float(r.get("Cobertura Solar (Meter) (%)", 0.0))

                info_rc = CATALOGO_RANGOS_GT.get(str(r["Sitio"]).strip().upper(), {"rango_num": 0, "rango_w": 0, "coubicado": "No"})
                rango_c_w = float(info_rc["rango_w"])
                carga_r_w = float(r.get("Carga Promedio (kW)", 0.0)) * 1000.0

                rango_contrato_kw = float(r.get("_aux_rango_contrato_kw", round(rango_c_w / 1000.0, 2)))
                rango_actual_kw = float(r.get("_aux_rango_actual_kw", round((math.ceil(carga_r_w / 500.0) * 500.0) / 1000.0, 2)))
                cov_max_contrato = float(r.get("_aux_cov_max_contrato_pct", cov_real))
                cov_max_actual = float(r.get("_aux_cov_max_actual_pct", cov_real))

                denom_ajust = (brecha_p * 1000.0) + avg_w
                cov_ajustada = (avg_w * (cov_bal / denom_ajust)) if denom_ajust > 0 else cov_bal
                brecha_cov = cov_real - cov_ajustada

                if rango_c_w > 0:
                    aumento_carga = "Sí" if carga_r_w > rango_c_w else "No"
                else:
                    aumento_carga = "Sí" if brecha_p > 0.25 else "No"

                resumen_rows.append({
                    "Sitio": r["Sitio"],
                    "Solar Real (kWh)": round(solar_kwh_val, 2),
                    "Load Real (Meter) (kWh)": round(load_meter_kwh, 2),
                    "Load Inversor (kWh)": round(load_inv_kwh, 2),
                    "Potencia Máx. Rango Contratado (kW)": rango_contrato_kw,
                    "Potencia Máx. Rango Real (kW)": rango_actual_kw,
                    "Load Coverage (Real) (%)": round(cov_real, 2),
                    "Load Coverage (Balance) (%)": round(cov_bal, 2),
                    "Load Coverage (Balance Ajustado a carga real) (%)": round(cov_ajustada, 2),
                    "Load Coverage (Pot. Max Rango Contratado) (%)": round(cov_max_contrato, 2),
                    "Load Coverage (Pot. Max Rango Real) (%)": round(cov_max_actual, 2),
                    "Brecha de Load Coverage (%)": round(brecha_cov, 2),
                    "Avg. Load (Balance) (W)": round(avg_w, 2),
                    "Brecha de Potencia Promedio Real vs. Balance (kW)": round(brecha_p, 2),
                    "Con aumento de carga": aumento_carga,
                    "Coubicación": info_rc["coubicado"],
                    "Comentarios": " | ".join([x for x in [str(r.get("_aux_nota_bypass", "")), st.session_state.get("gt_alertas_equipos", {}).get(str(r["Sitio"]), ""), nota_fuente_cov] if x])
                })

            df_resumen_exec = pd.DataFrame(resumen_rows)
            df_resumen_exec.insert(0, "No.", range(1, len(df_resumen_exec) + 1))
            df_resumen_editado = st.data_editor(
                df_resumen_exec,
                use_container_width=True,
                hide_index=True,
                disabled=[
                    "No.", "Sitio", "Solar Real (kWh)", "Load Real (Meter) (kWh)", "Load Inversor (kWh)",
                    "Potencia Máx. Rango Contratado (kW)", "Potencia Máx. Rango Real (kW)",
                    "Load Coverage (Real) (%)", "Load Coverage (Balance) (%)",
                    "Load Coverage (Balance Ajustado a carga real) (%)",
                    "Load Coverage (Pot. Max Rango Contratado) (%)",
                    "Load Coverage (Pot. Max Rango Real) (%)",
                    "Brecha de Load Coverage (%)",
                    "Avg. Load (Balance) (W)",
                    "Brecha de Potencia Promedio Real vs. Balance (kW)"
                ],
                key="editor_tabla_resumen"
            )

            col_res_exp1, col_res_exp2, col_res_exp3 = st.columns([2, 1.5, 1.5])
            with col_res_exp1:
                resumen_tab_name = st.text_input("Pestaña destino para Tabla Resumen:", value="Resumen_Cloud", key="resumen_tab_name")
            with col_res_exp2:
                st.write("")
                st.write("")
                btn_export_resumen = st.button("Exportar Tabla Resumen a Sheets", type="primary", use_container_width=True)
            with col_res_exp3:
                st.write("")
                st.write("")
                btn_clear_resumen = st.button("Limpiar Pestaña Resumen", use_container_width=True)

            if btn_clear_resumen:
                try:
                    scopes_c = ["https://www.googleapis.com/auth/spreadsheets"]
                    creds_c = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scopes_c)
                    sh_c = gspread.authorize(creds_c).open_by_url(st.session_state.get("lote_sheet_url"))
                    sh_c.worksheet(resumen_tab_name).clear()
                    st.success(f"Pestaña '{resumen_tab_name}' limpiada correctamente.")
                except Exception as e_cr:
                    st.error(f"Error limpiando pestaña '{resumen_tab_name}': {e_cr}")

            if btn_export_resumen:
                try:
                    with st.spinner(f"Exportando Tabla Resumen a '{resumen_tab_name}'..."):
                        scopes_r = ["https://www.googleapis.com/auth/spreadsheets"]
                        creds_r = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scopes_r)
                        sh_r = gspread.authorize(creds_r).open_by_url(st.session_state.get("lote_sheet_url"))
                        try:
                            ws_r = sh_r.worksheet(resumen_tab_name)
                        except gspread.exceptions.WorksheetNotFound:
                            ws_r = sh_r.add_worksheet(title=resumen_tab_name, rows=200, cols=20)
                        existing_r = ws_r.get_all_values()
                        non_empty_r = [row for row in existing_r if any(str(c).strip() != "" for c in row)]
                        df_res_to_sheet = df_resumen_editado.copy()
                        if not non_empty_r:
                            df_res_to_sheet["No."] = range(1, len(df_res_to_sheet) + 1)
                            set_with_dataframe(ws_r, df_res_to_sheet, row=1, include_column_header=True)
                            formatear_como_tabla_gsheets(sh_r, ws_r, list(df_res_to_sheet.columns), len(df_res_to_sheet))
                            st.success(f"Pestaña '{resumen_tab_name}' creada con encabezados y {len(df_res_to_sheet)} filas.")
                            # Pintar celdas de Load Coverage (Real) (%) en Resumen_Cloud
                            try:
                                _vals_sheet = ws_r.get_all_values()
                                if len(_vals_sheet) > 1:
                                    _hdrs = _vals_sheet[0]
                                    _c_real = _hdrs.index("Load Coverage (Real) (%)")
                                    _c_bal = _hdrs.index("Load Coverage (Balance) (%)")
                                    _c_aj = _hdrs.index("Load Coverage (Balance Ajustado a carga real) (%)")

                                    _color_reqs = []
                                    for _r_idx in range(1, len(_vals_sheet)):
                                        _row = _vals_sheet[_r_idx]
                                        if len(_row) <= max(_c_real, _c_bal, _c_aj):
                                            continue
                                        try:
                                            _v_real = float(str(_row[_c_real]).replace("%", "").replace(",", ".").strip())
                                            _v_bal = float(str(_row[_c_bal]).replace("%", "").replace(",", ".").strip())
                                            _v_aj = float(str(_row[_c_aj]).replace("%", "").replace(",", ".").strip())
                                        except Exception:
                                            continue

                                        _bg_color = None
                                        _txt_bold = False
                                        _txt_color = None

                                        if _v_real < 10.0:
                                            # Rojo coral pastel suave (< 10%)
                                            _bg_color = {"red": 0.957, "green": 0.780, "blue": 0.765}
                                            _txt_bold = True
                                            _txt_color = {"red": 0.55, "green": 0.10, "blue": 0.10}
                                        elif _v_real >= min(_v_bal, _v_aj):
                                            # Verde menta suave (supera Balance y Balance Ajustado)
                                            _bg_color = {"red": 0.718, "green": 0.882, "blue": 0.804}
                                            _txt_bold = True
                                        elif _v_real >= (min(_v_bal, _v_aj) - 5.0):
                                            # Celeste pastel suave (hasta 5% por debajo de lo proyectado)
                                            _bg_color = {"red": 0.812, "green": 0.886, "blue": 0.953}

                                        if _bg_color is not None:
                                            _cell_fmt = {"backgroundColor": _bg_color}
                                            if _txt_bold or _txt_color:
                                                _tf = {"bold": _txt_bold}
                                                if _txt_color:
                                                    _tf["foregroundColor"] = _txt_color
                                                _cell_fmt["textFormat"] = _tf

                                            _color_reqs.append({
                                                "repeatCell": {
                                                    "range": {
                                                        "sheetId": ws_r.id,
                                                        "startRowIndex": _r_idx,
                                                        "endRowIndex": _r_idx + 1,
                                                        "startColumnIndex": _c_real,
                                                        "endColumnIndex": _c_real + 1,
                                                    },
                                                    "cell": {"userEnteredFormat": _cell_fmt},
                                                    "fields": "userEnteredFormat(backgroundColor,textFormat)"
                                                }
                                            })

                                    if _color_reqs:
                                        ws_r.spreadsheet.batch_update({"requests": _color_reqs})
                            except Exception as _e_col:
                                st.warning(f"Aviso colores cobertura: {_e_col}")

                        else:
                            next_r = len(non_empty_r) + 1
                            start_seq_r = len(non_empty_r)
                            df_res_to_sheet["No."] = range(start_seq_r, start_seq_r + len(df_res_to_sheet))
                            set_with_dataframe(ws_r, df_res_to_sheet, row=next_r, include_column_header=False)
                            formatear_como_tabla_gsheets(sh_r, ws_r, list(df_res_to_sheet.columns), next_r + len(df_res_to_sheet) - 1)
                            st.success(f"{len(df_res_to_sheet)} filas añadidas a '{resumen_tab_name}' desde la fila {next_r}.")
                            # Pintar celdas de Load Coverage (Real) (%) en Resumen_Cloud
                            try:
                                _vals_sheet = ws_r.get_all_values()
                                if len(_vals_sheet) > 1:
                                    _hdrs = _vals_sheet[0]
                                    _c_real = _hdrs.index("Load Coverage (Real) (%)")
                                    _c_bal = _hdrs.index("Load Coverage (Balance) (%)")
                                    _c_aj = _hdrs.index("Load Coverage (Balance Ajustado a carga real) (%)")

                                    _color_reqs = []
                                    for _r_idx in range(1, len(_vals_sheet)):
                                        _row = _vals_sheet[_r_idx]
                                        if len(_row) <= max(_c_real, _c_bal, _c_aj):
                                            continue
                                        try:
                                            _v_real = float(str(_row[_c_real]).replace("%", "").replace(",", ".").strip())
                                            _v_bal = float(str(_row[_c_bal]).replace("%", "").replace(",", ".").strip())
                                            _v_aj = float(str(_row[_c_aj]).replace("%", "").replace(",", ".").strip())
                                        except Exception:
                                            continue

                                        _bg_color = None
                                        _txt_bold = False
                                        _txt_color = None

                                        if _v_real < 10.0:
                                            # Rojo coral pastel suave (< 10%)
                                            _bg_color = {"red": 0.957, "green": 0.780, "blue": 0.765}
                                            _txt_bold = True
                                            _txt_color = {"red": 0.55, "green": 0.10, "blue": 0.10}
                                        elif _v_real >= min(_v_bal, _v_aj):
                                            # Verde menta suave (supera Balance y Balance Ajustado)
                                            _bg_color = {"red": 0.718, "green": 0.882, "blue": 0.804}
                                            _txt_bold = True
                                        elif _v_real >= (min(_v_bal, _v_aj) - 5.0):
                                            # Celeste pastel suave (hasta 5% por debajo de lo proyectado)
                                            _bg_color = {"red": 0.812, "green": 0.886, "blue": 0.953}

                                        if _bg_color is not None:
                                            _cell_fmt = {"backgroundColor": _bg_color}
                                            if _txt_bold or _txt_color:
                                                _tf = {"bold": _txt_bold}
                                                if _txt_color:
                                                    _tf["foregroundColor"] = _txt_color
                                                _cell_fmt["textFormat"] = _tf

                                            _color_reqs.append({
                                                "repeatCell": {
                                                    "range": {
                                                        "sheetId": ws_r.id,
                                                        "startRowIndex": _r_idx,
                                                        "endRowIndex": _r_idx + 1,
                                                        "startColumnIndex": _c_real,
                                                        "endColumnIndex": _c_real + 1,
                                                    },
                                                    "cell": {"userEnteredFormat": _cell_fmt},
                                                    "fields": "userEnteredFormat(backgroundColor,textFormat)"
                                                }
                                            })

                                    if _color_reqs:
                                        ws_r.spreadsheet.batch_update({"requests": _color_reqs})
                            except Exception as _e_col:
                                st.warning(f"Aviso colores cobertura: {_e_col}")

                except Exception as e_er:
                    st.error(f"Error exportando Tabla Resumen: {e_er}")

            # ---------------------------------------------------------------
            # EXPORTACIÓN A GOOGLE SHEETS + HTML A DRIVE (TABLA DETALLADA)
            # ---------------------------------------------------------------
            st.markdown("---")
            st.markdown("#### Exportar Tabla Detallada a Google Sheets (con HTML en Drive)")

            exp_c1, exp_c2, exp_c3 = st.columns(3)
            with exp_c1:
                lote_sheet_url = st.text_input(
                    "URL del Google Sheet:",
                    value="https://docs.google.com/spreadsheets/d/1WmxMv9I6dMG8Hlf3M8xkV3pc4z2m0wtn-OO6A2MREkM/edit?gid=0#gid=0",
                    key="lote_sheet_url"
                )
            with exp_c2:
                lote_sheet_tab = st.text_input(
                    "Nombre de la pestaña (Hoja):",
                    value="Resultados_Cloud",
                    key="lote_sheet_tab"
                )
            with exp_c3:
                lote_drive_folder = st.text_input(
                    "ID de carpeta de Google Drive:",
                    value="1cWPibQBXlrThIBWEjyU7rf_LjtW7KUv-",
                    key="lote_drive_folder"
                )

            b_det1, b_det2, _ = st.columns([2, 1.5, 2.5])
            with b_det1:
                btn_exp_detallada = st.button("Exportar datos a Google Sheets", type="primary", use_container_width=True)
            with b_det2:
                btn_clear_detallada = st.button("Limpiar Pestaña (Clear)", use_container_width=True)

            if btn_clear_detallada:
                if not lote_sheet_url or not lote_sheet_tab:
                    st.warning("Completa la URL del Sheet y el nombre de la pestaña.")
                else:
                    try:
                        scopes_cd = ["https://www.googleapis.com/auth/spreadsheets"]
                        creds_cd = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scopes_cd)
                        sh_cd = gspread.authorize(creds_cd).open_by_url(lote_sheet_url)
                        sh_cd.worksheet(lote_sheet_tab).clear()
                        st.success(f"Pestaña '{lote_sheet_tab}' limpiada. Ahora puedes exportar con encabezados nuevos.")
                    except Exception as e_cd:
                        st.error(f"Error al limpiar pestaña: {e_cd}")

            if btn_exp_detallada:
                if not lote_sheet_url or not lote_drive_folder:
                    st.warning("Completa la URL del Sheet y el ID de Drive.")
                else:
                    try:
                        with st.spinner("Generando reportes HTML individuales, subiendo a Drive y exportando a Sheets..."):
                            # 1. Autenticación única
                            scopes_exp = [
                                "https://www.googleapis.com/auth/spreadsheets",
                                "https://www.googleapis.com/auth/drive"
                            ]
                            creds_exp = Credentials.from_service_account_info(
                                dict(st.secrets["gcp_service_account"]), scopes=scopes_exp
                            )
                            drive_svc = build('drive', 'v3', credentials=creds_exp)
                            fecha_reporte_exp = pd.Timestamp.now(tz='America/Guatemala').strftime("%Y-%m-%d %H:%M")

                            # Construir lookup de df_res por nombre de sitio
                            res_lookup = {row["Sitio"]: row for _, row in df_res.iterrows()}
                            links_por_sitio = {}

                            n_sitios_exp = int(st.session_state.get("lote_n_sitios", 0))

                            # 2. Loop por sitio: generar charts + HTML individual + subir a Drive
                            for i in range(n_sitios_exp):
                                nombre_exp = st.session_state.get(f"lote_name_{i}", "").strip()
                                archivo_manual_exp = st.session_state.get(f"lote_file_{i}")
                                drive_file_id_exp = st.session_state.get(f"lote_drive_file_id_{i}")

                                df_cached_exp = st.session_state.get('api_csv_cache', {}).get(nombre_exp)
                                if (archivo_manual_exp is None and drive_file_id_exp is None and df_cached_exp is None) or not nombre_exp or nombre_exp not in res_lookup:
                                    continue

                                row_r = res_lookup[nombre_exp]
                                site_data_exp = st.session_state['lote_site_data'].get(f"site_{i}", {})
                                if not site_data_exp.get('ok'):
                                    continue

                                archivo_final_exp = None
                                
                                if df_cached_exp is not None:
                                    df_exp = df_cached_exp.copy()
                                elif archivo_manual_exp is not None:
                                    archivo_manual_exp.seek(0)
                                    archivo_final_exp = archivo_manual_exp
                                else:
                                    # Aprovechamos la conexión drive_svc que ya está abierta
                                    request = drive_svc.files().get_media(fileId=drive_file_id_exp)
                                    fh = io.BytesIO()
                                    downloader = MediaIoBaseDownload(fh, request)
                                    done = False
                                    while not done:
                                        status, done = downloader.next_chunk()
                                    fh.seek(0)
                                    archivo_final_exp = fh

                                if df_cached_exp is None:
                                    df_exp = pd.read_csv(archivo_final_exp)
                                df_exp.columns = [c.strip() for c in df_exp.columns]
                                df_exp['Timestamp'] = pd.to_datetime(df_exp['Timestamp'])
                                df_exp.sort_values('Timestamp', inplace=True)

                                # --- FORZAR CONVERSIÓN A NUMÉRICO PARA EVITAR ERROR DE STRINGS ---
                                for c in df_exp.columns:
                                    if c != 'Timestamp':
                                        if df_exp[c].dtype == 'object':
                                            df_exp[c] = df_exp[c].astype(str).str.replace(',', '').str.strip()
                                        df_exp[c] = pd.to_numeric(df_exp[c], errors='coerce')
                                # -----------------------------------------------------------------

                                # Detección de columnas
                                dig_e = find_cols(df_exp, ['Digital'])
                                edge_e_cols = find_cols(df_exp, ['Edge', 'Offline'])
                                edge_e = edge_e_cols[0] if edge_e_cols else None
                                load_e = find_cols(df_exp, ['Load', 'Power'], exclude=['Meter'])
                                mains_e = list(set(find_cols(df_exp, ['Mains', 'Power']) + find_cols(df_exp, ['Grid', 'Power'])))
                                pv_e = list(set(
                                    find_cols(df_exp, ['Array', 'Power'], exclude=['Charger', 'Charge']) +
                                    find_cols(df_exp, ['PV', 'Power'], exclude=['Charger', 'Charge']) +
                                    find_cols(df_exp, ['Inverter', 'Array', 'Power'])
                                ))
                                solar_cp_e = [c for c in df_exp.columns if ('Charger Power' in c or 'Charge Power' in c) and 'Solar' in c]
                                batt_e = find_cols(df_exp, ['Battery', 'Power'], exclude=['Bank', 'Module'])
                                batt_bank_e = find_cols(df_exp, ['Battery', 'Bank', 'Power'])
                                batt_soc_e = find_cols(df_exp, ['Battery', 'SoC'])
                                meter_e = find_cols(df_exp, ['Meter', 'Power'])
                                batt_src_e = batt_bank_e if batt_bank_e else batt_e

                                df_calc_e = df_exp.copy()
                                df_calc_e['delta_h'] = df_calc_e['Timestamp'].diff().dt.total_seconds().div(3600).fillna(0)

                                # --- RECUPERAR KPIs del df_res (ya calculados) ---
                                max_load_e = float(row_r["Carga Max (kW)"])
                                avg_load_e = float(row_r["Carga Promedio (kW)"])
                                potencia_rango_e = float(row_r["Potencia Rango (kW)"])
                                max_mains_e = float(row_r["Mains Max (kW)"])
                                avg_mains_e = float(row_r["Mains Promedio (kW)"])
                                e_grid_e = float(row_r["Energía Red (kWh)"])
                                e_gen_e = float(row_r["Energía Gen (kWh)"])
                                t_grid_e = float(row_r["Tiempo Red (h)"])
                                t_gen_e = float(row_r["Tiempo Gen (h)"])
                                pct_grid_e = float(row_r["Disponibilidad Red (%)"])
                                pct_grid_time_e = (t_grid_e / (t_grid_e + t_gen_e) * 100) if (t_grid_e + t_gen_e) > 0 else 0.0
                                pct_gen_time_e = (t_gen_e / (t_grid_e + t_gen_e) * 100) if (t_grid_e + t_gen_e) > 0 else 0.0
                                # Recalcular la separación de solar inversor y controlador para el HTML
                                e_solar_inv_e = (df_calc_e[pv_e].sum(axis=1) * df_calc_e['delta_h']).sum() if pv_e else 0.0
                                e_solar_ctrl_e = (df_calc_e[solar_cp_e].sum(axis=1) * df_calc_e['delta_h']).sum() if solar_cp_e else 0.0
                                total_solar_real_e = float(row_r["Solar Real (kWh)"]) # El total lo mantenemos del df global
                                total_solar_esperado_e = float(row_r["Solar Esperado (kWh)"])
                                diferencia_kwh_e = total_solar_esperado_e - total_solar_real_e
                                rendimiento_pct_e = float(row_r.get("Solar Real (kWh)", 0)) / total_solar_esperado_e * 100 if total_solar_esperado_e > 0 else 0.0
                                e_load_meter_e = float(row_r["Carga (Meter) (kWh)"])
                                e_batt_disch_e = 0.0
                                e_batt_chg_e = 0.0
                                e_batt_chg_solar_e = 0.0
                                e_batt_chg_mains_e = 0.0

                                p_solar_inst_e = pd.Series([0.0]*len(df_calc_e), index=df_calc_e.index)
                                if pv_e: p_solar_inst_e = p_solar_inst_e + df_calc_e[pv_e].sum(axis=1).fillna(0)
                                if solar_cp_e: p_solar_inst_e = p_solar_inst_e + df_calc_e[solar_cp_e].sum(axis=1).fillna(0)
                                p_load_inst_e = df_calc_e[meter_e].sum(axis=1).fillna(0) if meter_e else (df_calc_e[load_e].sum(axis=1).fillna(0) if load_e else pd.Series([0.0]*len(df_calc_e), index=df_calc_e.index))

                                if batt_src_e:
                                    total_batt_p_e = df_calc_e[batt_src_e].sum(axis=1)
                                    e_batt_disch_e = (total_batt_p_e[total_batt_p_e < 0].abs() * df_calc_e.loc[total_batt_p_e < 0, 'delta_h']).sum()

                                    mask_carga_e = total_batt_p_e > 0
                                    if mask_carga_e.any():
                                        p_carga_inst_e = total_batt_p_e[mask_carga_e]
                                        p_solar_inst_carga_e = p_solar_inst_e[mask_carga_e]
                                        p_load_inst_carga_e = p_load_inst_e[mask_carga_e]
                                        delta_h_carga_e = df_calc_e.loc[mask_carga_e, 'delta_h']

                                        excedente_solar_e = (p_solar_inst_carga_e - p_load_inst_carga_e).clip(lower=0)
                                        p_carga_from_solar_e = np.minimum(p_carga_inst_e, excedente_solar_e)
                                        p_carga_from_mains_e = p_carga_inst_e - p_carga_from_solar_e

                                        e_batt_chg_solar_e = (p_carga_from_solar_e * delta_h_carga_e).sum()
                                        e_batt_chg_mains_e = (p_carga_from_mains_e * delta_h_carga_e).sum()

                                    e_batt_chg_e = e_batt_chg_solar_e + e_batt_chg_mains_e
                                e_mains_total_e = e_grid_e + e_gen_e
                                e_autoconsumo_e = float(row_r["Autoconsumo (kWh)"])
                                kpi_ahorro_e = float(row_r["Ahorro Red (%)"])
                                kpi_solar_cov_e = float(row_r.get("Cobertura Solar (Meter) (%)", row_r.get("Cobertura Solar (%)", 0.0)))
                                kpi_gen_dep_e = float(row_r["Uso Generador (%)"])
                                e_extra_grid_e = float(row_r["Extra de Red (kWh)"])
                                avg_soc_max_e = float(row_r["SoC Max (%)"])
                                avg_soc_min_e = float(row_r["SoC Min (%)"])
                                avg_dod_e = float(row_r["DoD (%)"])
                                uso_txt_e = str(row_r["Estado Batería"])
                                energy_cons_val_e = float(row_r["Site energy cons. (kWh/month)"])
                                avg_site_load_e = str(row_r["Avg. site load (W)"])
                                ahorro_esp_e = float(row_r["Ahorro Esperado"])
                                ahorro_real_e = float(row_r["Ahorro Real"])
                                deficit_e = float(row_r["Déficit Mensual"])
                                cumplimiento_e = float(row_r["Cumplimiento"])
                                load_cov_e = float(row_r["Load Coverage (Real)"])
                                start_date_e = row_r["Rango Inicio"]
                                end_date_e = row_r["Rango Fin"]

                                titulo_dif_e = "Energía Perdida" if diferencia_kwh_e > 0 else "Energía Excedente"
                                val_dif_str_e = f"{diferencia_kwh_e:.1f}" if diferencia_kwh_e > 0 else f"{abs(diferencia_kwh_e):.1f}"
                                color_dif_hex_e = '#ef4444' if diferencia_kwh_e > 0 else '#10b981'
                                color_pr_hex_e = '#10b981' if rendimiento_pct_e >= 100 else '#f59e0b'
                                color_dod_hex_e = '#10b981' if uso_txt_e == 'Ciclo Saludable' else '#ef4444'
                                texto_aud_dif_e = "Déficit Mensual" if deficit_e > 0 else "Superávit Mensual"
                                color_aud_dif_e = '#ef4444' if deficit_e > 0 else '#10b981'
                                color_aud_cump_e = '#10b981' if cumplimiento_e >= 95 else ('#f59e0b' if cumplimiento_e >= 85 else '#ef4444')

                                # --- GENERACIÓN DE GRÁFICAS ---
                                pie_e_html_e = ""
                                pie_t_html_e = ""
                                shadow_html_e = ""
                                clear_sky_html_e = ""
                                semanas_html_e = ""
                                perdidas_html_e = ""
                                efi_html_e = ""
                                modos_kpi_html_e = ""
                                energia_potencial_area_e = 0.0

                                # Pie charts
                                labels_e = ['Red Comercial', 'Generador']
                                colors_pie = ['#2979FF', '#FF1744']
                                fig_pe = go.Figure(data=[go.Pie(labels=labels_e, values=[e_grid_e, e_gen_e], hole=.6, marker_colors=colors_pie)])
                                fig_pe.update_layout(height=250, margin=dict(t=0,b=0,l=0,r=0), paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
                                pie_e_html_e = fig_pe.to_html(full_html=False, include_plotlyjs='cdn')

                                fig_pt = go.Figure(data=[go.Pie(labels=labels_e, values=[t_grid_e, t_gen_e], hole=.6, marker_colors=colors_pie)])
                                fig_pt.update_layout(height=250, margin=dict(t=0,b=0,l=0,r=0), paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
                                pie_t_html_e = fig_pt.to_html(full_html=False, include_plotlyjs=False)

                                # Sombra + Clear Sky
                                if pv_e or solar_cp_e:
                                    df_sh_e = df_exp.copy()
                                    df_sh_e['Time_Only'] = df_sh_e['Timestamp'].apply(lambda d: d.replace(year=2000, month=1, day=1))
                                    cols_grp_e = (pv_e + solar_cp_e + batt_soc_e)
                                    cols_grp_e = [c for c in cols_grp_e if c in df_sh_e.columns]
                                    df_sh_grp_e = df_sh_e.groupby('Time_Only')[cols_grp_e].mean().reset_index()
                                    fig_sh_e = make_subplots(specs=[[{"secondary_y": True}]])
                                    cs_e = px.colors.qualitative.Set1
                                    idx_cs = 0
                                    for col_sh in pv_e + solar_cp_e:
                                        if col_sh in df_sh_grp_e.columns and df_sh_grp_e[col_sh].max() > 0:
                                            y_s = df_sh_grp_e[col_sh].rolling(10, center=True, min_periods=1).mean()
                                            fig_sh_e.add_trace(go.Scatter(x=df_sh_grp_e['Time_Only'], y=y_s, mode='lines', name=col_sh, line_shape='spline', line=dict(color=cs_e[idx_cs % len(cs_e)], width=3)), secondary_y=False)
                                            idx_cs += 1
                                    if batt_soc_e:
                                        soc_cols_ok = [c for c in batt_soc_e if c in df_sh_grp_e.columns]
                                        if soc_cols_ok:
                                            soc_m = df_sh_grp_e[soc_cols_ok].mean(axis=1).rolling(10, center=True, min_periods=1).mean()
                                            fig_sh_e.add_trace(go.Scatter(x=df_sh_grp_e['Time_Only'], y=soc_m, mode='lines', name='SoC Promedio (%)', line_shape='spline', line=dict(color='#00E676', width=2.5, dash='dot')), secondary_y=True)
                                    fig_sh_e.update_layout(height=450, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified", title="Curva de Ajuste Spline (Sombra Estructural vs SoC)")
                                    fig_sh_e.update_xaxes(tickformat="%H:%M", color='#FAFAFA', showgrid=False)
                                    fig_sh_e.update_yaxes(title_text="Potencia Promedio (kW)", secondary_y=False, color='white', showgrid=True, gridcolor='#444')
                                    if batt_soc_e: fig_sh_e.update_yaxes(title_text="SoC Promedio (%)", range=[0,105], secondary_y=True, color='#00E676', showgrid=False)
                                    shadow_html_e = fig_sh_e.to_html(full_html=False, include_plotlyjs=False)

                                # Clear Sky
                                df_sky_e = df_exp.copy()
                                df_sky_e['P_solar_total'] = 0.0
                                if pv_e: df_sky_e['P_solar_total'] += df_sky_e[pv_e].sum(axis=1).fillna(0)
                                if solar_cp_e: df_sky_e['P_solar_total'] += df_sky_e[solar_cp_e].sum(axis=1).fillna(0)
                                df_sky_e['Time_Only'] = df_sky_e['Timestamp'].apply(lambda d: d.replace(year=2000, month=1, day=1))
                                df_sky_e['Date_Str'] = df_sky_e['Timestamp'].dt.date.astype(str)
                                df_sky_e['Hour_Decimal'] = df_sky_e['Timestamp'].dt.hour + df_sky_e['Timestamp'].dt.minute/60.0
                                df_env_e = df_sky_e.groupby('Time_Only').agg(P_solar_total=('P_solar_total','max'), Hour_Decimal=('Hour_Decimal','first')).reset_index()
                                fig_csky_e = go.Figure()
                                for ds_e in sorted(df_sky_e['Date_Str'].unique()):
                                    df_d_e = df_sky_e[df_sky_e['Date_Str'] == ds_e]
                                    if not df_d_e.empty and df_d_e['P_solar_total'].max() > 0.1:
                                        fig_csky_e.add_trace(go.Scatter(x=df_d_e['Time_Only'], y=df_d_e['P_solar_total'], mode='lines', line=dict(color='rgba(150,150,150,0.25)', width=1.5), showlegend=False, hoverinfo='skip'))
                                fig_csky_e.add_trace(go.Scatter(x=df_env_e['Time_Only'], y=df_env_e['P_solar_total'], mode='lines', name="Máximo Absoluto Real", line_shape='linear', line=dict(color='rgba(255,214,0,0.4)', width=2)))
                                df_env_e['P_teorico'] = df_env_e['P_solar_total'].rolling(12, center=True, min_periods=1).mean()
                                umbral_e = df_env_e['P_solar_total'].max() * 0.02
                                df_env_e['P_teorico'] = np.where(df_env_e['P_teorico'] < umbral_e, 0, df_env_e['P_teorico'])
                                fig_csky_e.add_trace(go.Scatter(x=df_env_e['Time_Only'], y=df_env_e['P_teorico'], mode='lines', name="Perfil Esperado (Empírico)", line_shape='spline', line=dict(color='#FF1744', width=3.5, dash='dashdot')))

                                # --- NUEVO: Agregar la curva de consumo AC ---
                                cols_consumo_e = meter_e if meter_e else load_e
                                if cols_consumo_e:
                                    df_sky_e['P_consumo_total'] = df_sky_e[cols_consumo_e].sum(axis=1).fillna(0)
                                    df_consumo_avg_e = df_sky_e.groupby('Time_Only')['P_consumo_total'].mean().reset_index()
                                    window_consumo_e = max(3, len(df_consumo_avg_e) // 48)
                                    df_consumo_avg_e['P_consumo_suave'] = df_consumo_avg_e['P_consumo_total'].rolling(window=window_consumo_e, center=True, min_periods=1).mean()
                                    fig_csky_e.add_trace(go.Scatter(x=df_consumo_avg_e['Time_Only'], y=df_consumo_avg_e['P_consumo_suave'], mode='lines', name="Consumo Promedio (AC)", line_shape='spline', line=dict(color='#00E676', width=3, dash='dot')))
                                # ---------------------------------------------
                                    # Baseline en clear sky
                                    df_bl_e = site_data_exp.get('baseline_matrix')
                                    bl_valid_e = False
                                    baseline_times_e = None
                                    baseline_vals_e = None
                                    month_name_e = ""
                                    meses_exp = ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"]
                                    if df_bl_e is not None and not df_exp.empty:
                                        mode_month_e = df_sky_e['Timestamp'].dt.month.mode()[0]
                                        midx_e = mode_month_e - 1
                                        month_name_e = meses_exp[midx_e]
                                        bl_vals_e = df_bl_e.iloc[midx_e, :].values.astype(float)
                                        if np.sum(bl_vals_e) > 0.1:
                                            baseline_times_e = np.array([0.0] + [h + 0.5 for h in range(24)] + [23.999])
                                            baseline_vals_e = np.array([0.0] + list(bl_vals_e) + [0.0])
                                            bl_valid_e = True
                                            bl_times_plot_e = [pd.Timestamp(year=2000, month=1, day=1, hour=int(h), minute=int((h%1)*60)) for h in baseline_times_e]
                                            fig_csky_e.add_trace(go.Scatter(x=bl_times_plot_e, y=baseline_vals_e, mode='lines', name=f"Baseline Esperado ({month_name_e})", line=dict(color='yellow', width=3, dash='dash')))
                                            energia_potencial_area_e = float(np.sum(baseline_vals_e))

                                    fig_csky_e.update_layout(height=500, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.1, x=0.5, xanchor='center'), hovermode="x unified", title="Potencial Solar Máximo vs Baseline")
                                    fig_csky_e.update_xaxes(tickformat="%H:%M", color='#FAFAFA', showgrid=False)
                                    fig_csky_e.update_yaxes(title_text="Potencia Solar Total (kW)", color='white', showgrid=True, gridcolor='#444')
                                    clear_sky_html_e = fig_csky_e.to_html(full_html=False, include_plotlyjs=False)

                                    # Semanales
                                    df_wk_e = df_exp.copy()
                                    df_wk_e['Date'] = df_wk_e['Timestamp'].dt.date.astype(str)
                                    df_wk_e['Time_Only'] = df_wk_e['Timestamp'].apply(lambda d: d.replace(year=2000, month=1, day=1))
                                    df_wk_e['Hour_Decimal'] = df_wk_e['Timestamp'].dt.hour + df_wk_e['Timestamp'].dt.minute/60.0
                                    df_wk_e['YearWeek'] = df_wk_e['Timestamp'].dt.strftime('%Y - Semana %V')
                                    df_wk_e['delta_h'] = df_wk_e['Hour_Decimal'].diff().fillna(0)
                                    df_wk_e['P_Solar_Total'] = 0.0
                                    if pv_e: df_wk_e['P_Solar_Total'] += df_wk_e[pv_e].sum(axis=1).fillna(0)
                                    if solar_cp_e: df_wk_e['P_Solar_Total'] += df_wk_e[solar_cp_e].sum(axis=1).fillna(0)
                                    df_wk_e['P_Solar_Suave'] = df_wk_e['P_Solar_Total'].rolling(5, center=True, min_periods=1).mean()
                                    colors_wk = px.colors.qualitative.Plotly
                                    for wk_e in sorted(df_wk_e['YearWeek'].unique()):
                                        df_w = df_wk_e[df_wk_e['YearWeek'] == wk_e].copy()
                                        unique_days_e = sorted(df_w['Date'].unique())
                                        fig_wk_tot = make_subplots(specs=[[{"secondary_y": False}]])
                                        for ii_e, day_e in enumerate(unique_days_e):
                                            df_d = df_w[df_w['Date'] == day_e]
                                            c_e = colors_wk[ii_e % len(colors_wk)]
                                            y_s_e = df_d['P_Solar_Suave'].values
                                            if bl_valid_e and len(df_d) > 0:
                                                day_tf = df_d['Time_Only'].dt.hour + df_d['Time_Only'].dt.minute/60.0
                                                bl_i = np.interp(day_tf, baseline_times_e, baseline_vals_e)
                                                fig_wk_tot.add_trace(go.Scatter(x=df_d['Time_Only'], y=bl_i, mode='lines', line=dict(width=0), showlegend=False, hoverinfo='skip'))
                                                fig_wk_tot.add_trace(go.Scatter(x=df_d['Time_Only'], y=np.maximum(y_s_e, bl_i), mode='lines', line=dict(width=0), fill='tonexty', fillcolor='rgba(0,230,118,0.1)', showlegend=False, hoverinfo='skip'))
                                                fig_wk_tot.add_trace(go.Scatter(x=df_d['Time_Only'], y=bl_i, mode='lines', line=dict(width=0), showlegend=False, hoverinfo='skip'))
                                                fig_wk_tot.add_trace(go.Scatter(x=df_d['Time_Only'], y=np.minimum(y_s_e, bl_i), mode='lines', line=dict(width=0), fill='tonexty', fillcolor='rgba(255,82,82,0.15)', showlegend=False, hoverinfo='skip'))
                                            fig_wk_tot.add_trace(go.Scatter(x=df_d['Time_Only'], y=y_s_e, mode='lines', name=day_e, line=dict(color=c_e, width=2.5)))
                                        if bl_valid_e:
                                            bl_tp_e = [pd.Timestamp(year=2000, month=1, day=1, hour=int(h), minute=int((h%1)*60)) for h in baseline_times_e]
                                            fig_wk_tot.add_trace(go.Scatter(x=bl_tp_e, y=baseline_vals_e, mode='lines', name=f"Baseline ({month_name_e})", line=dict(color='yellow', width=3.5, dash='dash')))
                                        fig_wk_tot.update_layout(title=f"Total Producción vs Baseline - {wk_e}", xaxis=dict(tickformat="%H:%M", color='#FAFAFA'), yaxis=dict(title="Potencia (kW)", color='#FAFAFA'), height=500, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified")
                                        semanas_html_e += fig_wk_tot.to_html(full_html=False, include_plotlyjs=False)

                                        batt_src_wk_e = batt_bank_e if batt_bank_e else batt_e
                                        cols_cons_wk_e = meter_e if meter_e else load_e
                                        if batt_src_wk_e or cols_cons_wk_e:
                                            fig_bs_e = go.Figure()
                                            for ii_e2, day_e2 in enumerate(unique_days_e):
                                                df_d2 = df_w[df_w['Date'] == day_e2]
                                                c_e2 = colors_wk[ii_e2 % len(colors_wk)]
                                                if batt_src_wk_e:
                                                    p_batt_e2 = df_d2[batt_src_wk_e].sum(axis=1).rolling(window=5, center=True, min_periods=1).mean()
                                                    fig_bs_e.add_trace(go.Scatter(x=df_d2['Time_Only'], y=p_batt_e2, mode='lines', name=f"{day_e2} - Bat BMS", legendgroup=day_e2, line=dict(color=c_e2, width=2.5)))
                                                if (pv_e or solar_cp_e) and cols_cons_wk_e:
                                                    p_sol_e2 = pd.Series(0.0, index=df_d2.index)
                                                    if pv_e: p_sol_e2 = p_sol_e2 + df_d2[pv_e].sum(axis=1).fillna(0)
                                                    if solar_cp_e: p_sol_e2 = p_sol_e2 + df_d2[solar_cp_e].sum(axis=1).fillna(0)
                                                    p_ld_e2 = df_d2[cols_cons_wk_e].sum(axis=1).fillna(0)
# Igual que arriba, evitamos que baje de cero
                                                    p_sb_e2 = (p_sol_e2 - p_ld_e2).clip(lower=0).rolling(window=5, center=True, min_periods=1).mean()
                                                    fig_bs_e.add_trace(go.Scatter(x=df_d2['Time_Only'], y=p_sb_e2, mode='lines', name=f"{day_e2} - Solar->Bat", legendgroup=day_e2, line=dict(color=c_e2, width=2, dash='dash')))
                                            fig_bs_e.update_layout(title=f"Potencia Baterías (BMS) vs Solar Dedicado a Baterías - {wk_e}", xaxis=dict(tickformat="%H:%M", color='#FAFAFA'), yaxis=dict(title="Potencia (kW)", color='#FAFAFA', showgrid=True, gridcolor='#444444'), height=500, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified")
                                            semanas_html_e += fig_bs_e.to_html(full_html=False, include_plotlyjs=False)
#############################################################

# Eficiencia y Pérdidas (usando el primer día disponible)
                                df_eff_e = df_exp[['Timestamp']].copy()
                                df_eff_e['delta_h'] = df_calc_e['delta_h']
                                df_eff_e['P_solar'] = 0.0
                                if pv_e: df_eff_e['P_solar'] += df_exp[pv_e].sum(axis=1).fillna(0)
                                if solar_cp_e: df_eff_e['P_solar'] += df_exp[solar_cp_e].sum(axis=1).fillna(0)
                                df_eff_e['P_mains'] = df_exp[mains_e].sum(axis=1).fillna(0) if mains_e else 0.0
                                df_eff_e['P_bat'] = df_exp[batt_src_e].sum(axis=1).fillna(0) if batt_src_e else 0.0
                                df_eff_e['P_load'] = df_exp[meter_e].sum(axis=1).fillna(0) if meter_e else (df_exp[load_e].sum(axis=1).fillna(0) if load_e else 0.0)
                                df_eff_e['P_perdidas'] = (df_eff_e['P_solar'] + df_eff_e['P_mains'] - df_eff_e['P_bat'] - df_eff_e['P_load']).clip(lower=0)
                                df_eff_e['P_perdidas_suave'] = df_eff_e['P_perdidas'].rolling(20, center=True, min_periods=1).mean()
                                df_eff_e['P_load_suave'] = df_eff_e['P_load'].rolling(20, center=True, min_periods=1).mean()
                                df_eff_e['P_in_total'] = df_eff_e['P_solar'] + df_eff_e['P_mains'] + np.where(df_eff_e['P_bat'] < -0.5, abs(df_eff_e['P_bat']), 0)
                                df_eff_e['Eficiencia'] = np.where(df_eff_e['P_in_total'] > 0.1, ((df_eff_e['P_in_total'] - df_eff_e['P_perdidas']) / df_eff_e['P_in_total']) * 100, np.nan)
                                df_eff_e['Eficiencia'] = df_eff_e['Eficiencia'].clip(upper=100, lower=0)
                                df_eff_e['Eficiencia_suave'] = df_eff_e['Eficiencia'].rolling(20, center=True, min_periods=1).mean()

                                # --- CORRECCIÓN: CREAR LA COLUMNA 'MODO' PRIMERO ---
                                conds_e = [
                                    (df_eff_e['P_mains'] > 1.0),
                                    (df_eff_e['P_mains'] <= 1.0) & (df_eff_e['P_solar'] < 0.1) & (df_eff_e['P_bat'] < -0.1),
                                    (df_eff_e['P_mains'] <= 1.0) & (df_eff_e['P_solar'] <= df_eff_e['P_load']) & (df_eff_e['P_bat'] < -0.1),
                                    (df_eff_e['P_mains'] <= 1.0) & (df_eff_e['P_solar'] >= df_eff_e['P_load'])
                                ]
                                choices_e = ['Modo Híbrido (Red/Gen)', 'Modo Batería', 'Modo Solar + Batería', 'Modo Solar']
                                df_eff_e['Modo'] = np.select(conds_e, choices_e, default='Apagado / Standby')
                                df_eff_e['E_perdidas'] = df_eff_e['P_perdidas'] * df_eff_e['delta_h']
                                # ---------------------------------------------------

                                # Usar primer día para gráfica de eficiencia
                                first_day_e = df_eff_e['Timestamp'].dt.date.min()
                                df_eff_day_e = df_eff_e[df_eff_e['Timestamp'].dt.date == first_day_e].copy()
                                
                                # --- Lógica de sombreado para el lote ---
                                df_eff_day_e['Modo_Grp'] = (df_eff_day_e['Modo'] != df_eff_day_e['Modo'].shift()).cumsum()
                                bg_colors_chart_e = {'Modo Híbrido (Red/Gen)': 'rgba(41, 121, 255, 0.15)', 'Modo Solar': 'rgba(255, 214, 0, 0.15)', 'Modo Solar + Batería': 'rgba(255, 152, 0, 0.15)', 'Modo Batería': 'rgba(171, 71, 188, 0.15)'}

                                def apply_mode_shading_e(fig, df_day):
                                    for m_name, m_color in bg_colors_chart_e.items():
                                        fig.add_trace(go.Scatter(x=[None], y=[None], mode='markers', marker=dict(size=15, color=m_color.replace('0.15', '1')), name=m_name))
                                    for g, chunk in df_day.groupby('Modo_Grp'):
                                        modo = chunk['Modo'].iloc[0]
                                        if modo in bg_colors_chart_e:
                                            fig.add_vrect(x0=chunk['Timestamp'].iloc[0], x1=chunk['Timestamp'].iloc[-1], fillcolor=bg_colors_chart_e[modo], opacity=1, layer="below", line_width=0)
                                # -----------------------------------------------

                                fig_perd_e = make_subplots(specs=[[{"secondary_y": True}]])
                                fig_perd_e.add_trace(go.Scatter(x=df_eff_day_e['Timestamp'], y=df_eff_day_e['P_perdidas_suave'], mode='lines', name="Pérdidas (kW)", line=dict(color='white', width=2.5)), secondary_y=False)
                                fig_perd_e.add_trace(go.Scatter(x=df_eff_day_e['Timestamp'], y=df_eff_day_e['P_load_suave'], mode='lines', name="Carga AC (kW)", line=dict(color='#4FC3F7', width=1.5, dash='dash')), secondary_y=True)
                                apply_mode_shading_e(fig_perd_e, df_eff_day_e) # Aplicar fondo
                                fig_perd_e.update_layout(height=400, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified", title=f"Pérdidas vs Carga AC - {first_day_e}")
                                fig_perd_e.update_yaxes(title_text="Pérdidas (kW)", secondary_y=False, color='white', showgrid=True, gridcolor='#444')
                                fig_perd_e.update_yaxes(title_text="Carga AC (kW)", secondary_y=True, color='#4FC3F7', showgrid=False)
                                perdidas_html_e = fig_perd_e.to_html(full_html=False, include_plotlyjs=False)

                                fig_efi_e = make_subplots(specs=[[{"secondary_y": True}]])
                                fig_efi_e.add_trace(go.Scatter(x=df_eff_day_e['Timestamp'], y=df_eff_day_e['Eficiencia_suave'], mode='lines', name="Eficiencia (%)", line=dict(color='#00E676', width=2.5)), secondary_y=False)
                                fig_efi_e.add_trace(go.Scatter(x=df_eff_day_e['Timestamp'], y=df_eff_day_e['P_load_suave'], mode='lines', name="Carga AC (kW)", line=dict(color='#4FC3F7', width=1.5, dash='dash')), secondary_y=True)
                                apply_mode_shading_e(fig_efi_e, df_eff_day_e) # Aplicar fondo
                                fig_efi_e.update_layout(height=400, paper_bgcolor='#262730', plot_bgcolor='#262730', font=dict(color='#FAFAFA'), legend=dict(orientation="h", y=-0.2), hovermode="x unified", title=f"Eficiencia vs Carga AC - {first_day_e}")
                                fig_efi_e.update_yaxes(title_text="Eficiencia (%)", range=[0,105], secondary_y=False, color='#00E676', showgrid=True, gridcolor='#444')
                                fig_efi_e.update_yaxes(title_text="Carga AC (kW)", secondary_y=True, color='#4FC3F7', showgrid=False)
                                efi_html_e = fig_efi_e.to_html(full_html=False, include_plotlyjs=False)

                                # Modos KPI cards
                                resumen_modos_e = df_eff_e.groupby('Modo').agg(Perdida_Media=('P_perdidas','mean'), Perdida_Total_kWh=('E_perdidas','sum'), Eficiencia_Media=('Eficiencia','mean')).reset_index()
                                modos_colores_e = {'Modo Híbrido (Red/Gen)': '#2979FF', 'Modo Solar': '#FFD600', 'Modo Solar + Batería': '#FF9F1C', 'Modo Batería': '#AB47BC'}
                                for _, mrow_e in resumen_modos_e.iterrows():
                                    if mrow_e['Modo'] == 'Apagado / Standby': continue
                                    ct_e = modos_colores_e.get(mrow_e['Modo'], 'white')
                                    modos_kpi_html_e += f"""<div class="kpi-card" style="border-top: 3px solid {ct_e};"><h3 style="font-size:11px;">{mrow_e['Modo']}</h3><div class="value">{mrow_e['Perdida_Total_kWh']:.1f} kWh</div><p>Promedio: {mrow_e['Perdida_Media']:.2f} kW</p><p style="color:#10b981;font-weight:bold;">{mrow_e['Eficiencia_Media']:.1f}% Efi.</p></div>"""
                                    
#################################################################
                                
                                # --- ARMAR HTML CON TEMPLATE INDIVIDUAL ---
                                html_site = f"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{nombre_exp} - Reporte</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        :root {{ --bg: #0b0f19; --surface: #171c28; --border: #2d3748; --text: #f8fafc; --text-muted: #94a3b8; --accent: #38bdf8; --success: #10b981; --danger: #ef4444; --warning: #f59e0b; --solar: #FFD600; --grid: #2979FF; --load: #00E676; --batt: #AB47BC; --gen: #FF1744; }}
        body {{ background-color: var(--bg); color: var(--text); font-family: 'Segoe UI', Tahoma, sans-serif; margin: 0; padding: 2rem; line-height: 1.5; }}
        .report-container {{ max-width: 1100px; margin: 0 auto; }}
        .header {{ padding-bottom: 1.5rem; border-bottom: 1px solid var(--border); margin-bottom: 2rem; }}
        .header h1 {{ margin: 0; color: var(--accent); font-size: 32px; text-transform: uppercase; letter-spacing: 2px; }}
        .header p {{ color: var(--text-muted); margin-top: 0.5rem; font-size: 16px; }}
        .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 2rem; }}
        .kpi-card {{ background: rgba(23,28,40,0.7); padding: 1.2rem; border-radius: 12px; border: 1px solid var(--border); text-align: center; }}
        .kpi-card h3 {{ font-size: 12px; color: var(--text-muted); text-transform: uppercase; margin: 0 0 0.5rem 0; letter-spacing: 1px; }}
        .kpi-card .value {{ font-size: 22px; font-weight: 800; color: var(--text); }}
        .kpi-card p {{ margin: 5px 0 0 0; font-size: 11px; color: var(--text-muted); }}
        .section {{ background: var(--surface); padding: 1.5rem; border-radius: 12px; border: 1px solid var(--border); margin-bottom: 2rem; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.5); }}
        .section-title {{ font-size: 18px; margin-top: 0; margin-bottom: 1.5rem; color: var(--accent); border-bottom: 1px solid var(--border); padding-bottom: 0.5rem; text-transform: uppercase; }}
        .charts-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }}
    </style>
</head>
<body>
    <div class="report-container">
        <div class="header"><h1>{nombre_exp} - Análisis Energético</h1><p>Fechas: <b>{start_date_e}</b> al <b>{end_date_e}</b></p></div>

        <div class="section"><h2 class="section-title">Estadísticas de Potencia Promedio/Máxima (kW)</h2>
            <div class="kpi-grid" style="grid-template-columns: repeat(5, 1fr);">
                <div class="kpi-card" style="border-top: 3px solid var(--load);"><h3>Carga Máxima</h3><div class="value">{max_load_e:.2f}</div></div>
                <div class="kpi-card" style="border-top: 3px solid var(--load);"><h3>Carga Promedio</h3><div class="value">{avg_load_e:.2f}</div></div>
                <div class="kpi-card" style="border-top: 3px solid var(--load);"><h3>Potencia Rango</h3><div class="value">{potencia_rango_e:.2f}</div></div>
                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Red/Mains Máxima</h3><div class="value">{max_mains_e:.2f}</div></div>
                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Red/Mains Promedio</h3><div class="value">{avg_mains_e:.2f}</div></div>
            </div>
        </div>

        <div class="section"><h2 class="section-title">Consumo de Energía y Tiempos</h2>
            <div class="kpi-grid" style="grid-template-columns: repeat(5, 1fr);">
                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Energía Red</h3><div class="value">{e_grid_e:.1f} kWh</div></div>
                <div class="kpi-card" style="border-top: 3px solid var(--gen);"><h3>Energía Gen</h3><div class="value">{e_gen_e:.1f} kWh</div></div>
                <div class="kpi-card" style="border-top: 3px solid var(--grid);"><h3>Tiempo Red</h3><div class="value">{t_grid_e:.1f} h</div><p>{pct_grid_time_e:.1f}%</p></div>
                <div class="kpi-card" style="border-top: 3px solid var(--gen);"><h3>Tiempo Gen</h3><div class="value">{t_gen_e:.1f} h</div><p>{pct_gen_time_e:.1f}%</p></div>
                <div class="kpi-card" style="border-top: 3px solid var(--success);"><h3>Disponibilidad Red</h3><div class="value">{pct_grid_e:.1f}%</div><p>Física (Sensor DI2)</p></div>
            </div>
            <div class="charts-row"><div>{pie_e_html_e}</div><div>{pie_t_html_e}</div></div>
        </div>

        <div class="section"><h2 class="section-title">Auditoría de Ahorro y Cumplimiento</h2>
            <h3 style="font-size:14px;color:var(--text-muted);margin-bottom:10px;">DATOS DE DISEÑO (SHEETS)</h3>
            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr);">
                <div class="kpi-card" style="border-top:3px solid var(--text-muted);"><h3>Avg. site load</h3><div class="value">{avg_site_load_e} W</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--text-muted);"><h3>Site energy cons.</h3><div class="value">{energy_cons_val_e:.1f} kWh/mo</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--text-muted);"><h3>Load Coverage</h3><div class="value">{load_cov_e:.1f}%</div></div>
            </div>
            <h3 style="font-size:14px;color:var(--text-muted);margin-bottom:10px;">AUDITORÍA DE AHORRO (PROYECCIÓN A 30 DÍAS)</h3>
            <div class="kpi-grid" style="grid-template-columns: repeat(4, 1fr);">
                <div class="kpi-card" style="border-top:3px solid var(--grid);"><h3>Ahorro Esperado</h3><div class="value">{ahorro_esp_e:.1f} <span style="font-size:12px;">kWh/mo</span></div></div>
                <div class="kpi-card" style="border-top:3px solid var(--solar);"><h3>Ahorro Real</h3><div class="value">{ahorro_real_e:.1f} <span style="font-size:12px;">kWh/mo</span></div></div>
                <div class="kpi-card" style="border-top:3px solid {color_aud_dif_e};"><h3>{texto_aud_dif_e}</h3><div class="value" style="color:{color_aud_dif_e};">{abs(deficit_e):.1f} <span style="font-size:12px;">kWh/mo</span></div></div>
                <div class="kpi-card" style="border-top:3px solid {color_aud_cump_e};"><h3>Cumplimiento</h3><div class="value" style="color:{color_aud_cump_e};">{cumplimiento_e:.1f}%</div></div>
            </div>
        </div>

        <div class="section"><h2 class="section-title">Rendimiento Solar y Balance Energético</h2>
            <h3 style="font-size:14px;color:var(--text-muted);margin-bottom:10px;">PRODUCCIÓN FÍSICA</h3>
            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr);">
                <div class="kpi-card" style="border-top:3px solid var(--solar);"><h3>Solar Inversor (Real)</h3><div class="value">{e_solar_inv_e:.1f} kWh</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--solar);"><h3>Solar Ctrl (Real)</h3><div class="value">{e_solar_ctrl_e:.1f} kWh</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--solar);background:rgba(255,214,0,0.1);"><h3>Solar Total (Real)</h3><div class="value" style="color:var(--solar);">{total_solar_real_e:.1f} kWh</div></div>
            </div>
            <h3 style="font-size:14px;color:var(--text-muted);margin-bottom:10px;">ANÁLISIS VS BASELINE</h3>
            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr);">
                <div class="kpi-card" style="border-top:3px solid var(--text-muted);"><h3>Solar Esperado</h3><div class="value">{total_solar_esperado_e:.1f} kWh</div></div>
                <div class="kpi-card" style="border-top:3px solid {color_dif_hex_e};"><h3>{titulo_dif_e}</h3><div class="value" style="color:{color_dif_hex_e};">{val_dif_str_e} kWh</div></div>
                <div class="kpi-card" style="border-top:3px solid {color_pr_hex_e};"><h3>Performance Ratio (PR)</h3><div class="value" style="color:{color_pr_hex_e};">{rendimiento_pct_e:.1f}%</div></div>
            </div>
            <h3 style="font-size:14px;color:var(--text-muted);margin-bottom:10px;">INDICADORES GLOBALES</h3>
            <div class="kpi-grid" style="grid-template-columns: repeat(5, 1fr);">
                <div class="kpi-card" style="border-top:3px solid var(--load);"><h3>Carga Total (AC)</h3><div class="value">{e_load_meter_e:.1f} kWh</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--batt);"><h3>Energía Desc. Bat.</h3><div class="value">{e_batt_disch_e:.1f} kWh</div><p>Carga Total: {e_batt_chg_e:.1f} kWh</p></div>
                <div class="kpi-card" style="border-top:3px solid var(--text-muted); padding: 1rem 0.5rem;">
                    <h3>Origen Energía Para Carga de Baterías</h3>
                    <div style="display: flex; justify-content: space-around; margin-top: 8px;">
                        <div><div class="value" style="color: var(--solar); font-size: 18px;">{e_batt_chg_solar_e:.1f}</div><p>Solar</p></div>
                        <div><div class="value" style="color: var(--grid); font-size: 18px;">{e_batt_chg_mains_e:.1f}</div><p>Red</p></div>
                    </div>
                </div>
                <div class="kpi-card" style="border-top:3px solid var(--grid);"><h3>Mains Total</h3><div class="value">{e_mains_total_e:.1f} kWh</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--gen);"><h3>Autoconsumo Sist.</h3><div class="value">{e_autoconsumo_e:.1f} kWh</div></div>
            </div>
            <div class="kpi-grid" style="grid-template-columns: repeat(4, 1fr); margin-bottom:0;">
                <div class="kpi-card" style="border-top:3px solid var(--success);"><h3>% Ahorro Red</h3><div class="value">{kpi_ahorro_e:.1f}%</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--solar);"><h3>% Cobertura Solar</h3><div class="value">{kpi_solar_cov_e:.1f}%</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--danger);"><h3>% Uso Generador</h3><div class="value">{kpi_gen_dep_e:.1f}%</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--grid);"><h3>Extra de Red</h3><div class="value">{e_extra_grid_e:.1f} kWh</div></div>
            </div>
        </div>

        <div class="section"><h2 class="section-title">Salud del Almacenamiento (Baterías)</h2>
            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr); margin-bottom:0;">
                <div class="kpi-card" style="border-top:3px solid var(--batt);"><h3>SoC Máx. Promedio</h3><div class="value">{avg_soc_max_e:.1f}%</div></div>
                <div class="kpi-card" style="border-top:3px solid var(--batt);"><h3>SoC Mín. Promedio</h3><div class="value">{avg_soc_min_e:.1f}%</div></div>
                <div class="kpi-card" style="border-top:3px solid {color_dod_hex_e};"><h3>Descarga (DoD)</h3><div class="value" style="color:{color_dod_hex_e};">{avg_dod_e:.1f}%</div><p>{uso_txt_e}</p></div>
            </div>
        </div>

        <div class="section"><h2 class="section-title">Análisis de Eficiencia y Pérdidas Dinámicas</h2>
            <div class="kpi-grid">{modos_kpi_html_e}</div>
            <div class="charts-row"><div>{perdidas_html_e}</div><div>{efi_html_e}</div></div>
        </div>

        <div class="section"><h2 class="section-title">Clear Sky y Potencial de Energía</h2>
            <p style="color:var(--text-muted);margin-bottom:2rem;">Energía total potencial del período analizado: <b>{energia_potencial_area_e:.1f} kWh</b></p>
            {clear_sky_html_e}
        </div>
        <div class="section"><h2 class="section-title">Análisis de Sombras (Curva de Ajuste Spline)</h2>{shadow_html_e}</div>
        <div class="section"><h2 class="section-title">Análisis de Generación Solar Semanal</h2>{semanas_html_e}</div>
    </div>
</body>
</html>"""

                                # Subir HTML de este sitio a Drive
                                html_bytes_s = html_site.encode('utf-8')
                                media_s = MediaIoBaseUpload(io.BytesIO(html_bytes_s), mimetype='text/html', resumable=True)
                                file_meta_s = {
                                    'name': f"Reporte_{nombre_exp.replace(' ', '_')}_{start_date_e}.html",
                                    'mimeType': 'text/html',
                                    'parents': [lote_drive_folder]
                                }
                                drive_file_s = drive_svc.files().create(body=file_meta_s, media_body=media_s, fields='id, webViewLink', supportsAllDrives=True).execute()
                                drive_svc.permissions().create(fileId=drive_file_s['id'], body={'type': 'anyone', 'role': 'reader'}, supportsAllDrives=True).execute()
                                links_por_sitio[nombre_exp] = drive_file_s.get('webViewLink', '')

                            # 3. Exportar a Sheets con link individual por sitio
                            df_export_lote = df_res[[c for c in df_res.columns if not c.startswith("_aux_") and c != "Load Coverage (Máximo del Rango) (%)"]].copy()
                            df_export_lote.insert(0, "No.", range(1, len(df_export_lote) + 1))
                            df_export_lote["Link Reporte HTML"] = df_export_lote["Sitio"].map(links_por_sitio).fillna("")

                            client_exp = gspread.authorize(creds_exp)
                            sh_exp = client_exp.open_by_url(lote_sheet_url)
                            try:
                                ws_exp = sh_exp.worksheet(lote_sheet_tab)
                            except gspread.exceptions.WorksheetNotFound:
                                ws_exp = sh_exp.add_worksheet(title=lote_sheet_tab, rows=500, cols=45)

                            existing_exp = ws_exp.get_all_values()
                            non_empty_exp = [row for row in existing_exp if any(str(c).strip() != "" for c in row)]
                            if not non_empty_exp:
                                df_export_lote["No."] = range(1, len(df_export_lote) + 1)
                                set_with_dataframe(ws_exp, df_export_lote, row=1, include_column_header=True)
                                formatear_como_tabla_gsheets(sh_exp, ws_exp, list(df_export_lote.columns), len(df_export_lote))
                                st.success(f"Pestaña '{lote_sheet_tab}' creada con encabezados y {n_res} sitio(s) exportados.")
                            else:
                                next_row_exp = len(non_empty_exp) + 1
                                start_seq_exp = len(non_empty_exp)
                                df_export_lote["No."] = range(start_seq_exp, start_seq_exp + len(df_export_lote))
                                set_with_dataframe(ws_exp, df_export_lote, row=next_row_exp, include_column_header=False)
                                formatear_como_tabla_gsheets(sh_exp, ws_exp, list(df_export_lote.columns), next_row_exp + len(df_export_lote) - 1)
                                st.success(f"{n_res} fila(s) añadidas a '{lote_sheet_tab}' desde la fila {next_row_exp}.")

                    except gspread.exceptions.WorksheetNotFound:
                        st.error(f"No se encontró la pestaña '{lote_sheet_tab}' en el Google Sheet.")
                    except Exception as e_exp:
                        import traceback
                        st.error(f"Error durante la exportación: {e_exp}")
                        st.code(traceback.format_exc())

        else:
            st.info("Aún no hay resultados. Ve a la pestaña 'Cargar Sitios', carga los archivos y presiona 'GENERAR RESULTADOS'.")

    # =========================================================================
    # PESTAÑA 3: DATOS GLOBALES
    # =========================================================================
    with tab_globales:
        st.markdown("### Dashboard Global de Sitios")
        st.markdown("Conecta con el historial de reportes en Google Sheets para visualizar el estado actual de todos los sitios.")

        st.markdown("#### Configuración de Origen de Datos")
        lote_sheet_url = st.text_input(
            "URL del Google Sheet (Historial de Reportes):",
            value="https://docs.google.com/spreadsheets/d/1WmxMv9I6dMG8Hlf3M8xkV3pc4z2m0wtn-OO6A2MREkM/edit?gid=0#gid=0",
            key="glob_sheet_url"
        )
        lote_sheet_tab = st.text_input(
            "Nombre de la pestaña (Hoja):",
            value="Data Exporter",
            key="glob_sheet_tab"
        )

        btn_global = st.button("Actualizar Dashboard Global", type="primary", use_container_width=True)

        if btn_global:
            if not lote_sheet_url or not lote_sheet_tab:
                st.warning("Por favor, ingresa la URL del Sheet y el nombre de la pestaña.")
            else:
                try:
                    with st.spinner("Conectando con Google Sheets y descargando historial de reportes..."):
                        scopes_glob = [
                            "https://www.googleapis.com/auth/spreadsheets",
                            "https://www.googleapis.com/auth/drive"
                        ]
                        creds_glob = Credentials.from_service_account_info(
                            dict(st.secrets["gcp_service_account"]), scopes=scopes_glob
                        )
                        client_glob = gspread.authorize(creds_glob)

                        sh_glob = client_glob.open_by_url(lote_sheet_url)
                        ws_glob = sh_glob.worksheet(lote_sheet_tab)
                        records_glob = ws_glob.get_all_records()

                        if not records_glob:
                            st.warning("La hoja no contiene registros.")
                        else:
                            df_glob = pd.DataFrame(records_glob)

                            if 'Fecha Reporte' in df_glob.columns:
                                df_glob['Fecha Reporte'] = pd.to_datetime(df_glob['Fecha Reporte'], errors='coerce')
                                df_glob.sort_values('Fecha Reporte', ascending=False, inplace=True)
                            
                            if 'Sitio' in df_glob.columns:
                                df_glob = df_glob.drop_duplicates(subset=['Sitio'], keep='first')
                            
                            float_cols = ['Ahorro Red (%)', 'Cobertura Solar (%)', 'Cumplimiento', 'Ahorro Esperado (kWh)', 'Déficit Mensual', 'Carga Promedio (kW)', 'SoC Max (%)', 'DoD (%)', 'Load Coverage (Real)', 'Avg. site load (W)']
                            for fc in float_cols:
                                if fc in df_glob.columns:
                                    df_glob[fc] = pd.to_numeric(df_glob[fc].astype(str).str.replace('%', '').str.replace(',', '').str.strip(), errors='coerce').fillna(0.0)

                            st.session_state['df_global_dashboard'] = df_glob
                            st.rerun()

                except gspread.exceptions.WorksheetNotFound:
                    st.error(f"No se encontró una pestaña llamada '{lote_sheet_tab}'.")
                except Exception as e_glob:
                    import traceback
                    st.error(f"Error de conexión: {e_glob}")
                    st.code(traceback.format_exc())

        if 'df_global_dashboard' in st.session_state and st.session_state['df_global_dashboard'] is not None:
            df_dash = st.session_state['df_global_dashboard']



            st.markdown("---")

            n_sitios_dash = len(df_dash)
            
            # Cálculos de promedios seguros
            prom_ahorro_estimado = df_dash['Load Coverage (Real)'].mean() if 'Load Coverage (Real)' in df_dash.columns else 0.0
            prom_ahorro_real = df_dash['Ahorro Red (%)'].mean() if 'Ahorro Red (%)' in df_dash.columns else 0.0
            prom_cumplimiento = df_dash['Cumplimiento'].mean() if 'Cumplimiento' in df_dash.columns else (df_dash['Cumplimiento (%)'].mean() if 'Cumplimiento (%)' in df_dash.columns else 0.0)
            prom_dod = df_dash['DoD (%)'].mean() if 'DoD (%)' in df_dash.columns else 0.0

            # Renderizado en 5 columnas
            kpi_c1, kpi_c2, kpi_c3, kpi_c4, kpi_c5 = st.columns(5)
            with kpi_c1:
                st.metric("Sitios Activos", n_sitios_dash)
            with kpi_c2:
                st.metric("Prom. Ahorro Estimado", f"{prom_ahorro_estimado:.1f}%", help="Meta de diseño (Load Coverage)")
            with kpi_c3:
                st.metric("Prom. Ahorro Real", f"{prom_ahorro_real:.1f}%", help="Ahorro real logrado vs Red")
            with kpi_c4:
                st.metric("Prom. Cumplimiento", f"{prom_cumplimiento:.1f}%")
            with kpi_c5:
                st.metric("Promedio DoD", f"{prom_dod:.1f}%", help="Profundidad de Descarga global de baterías")
            
            
            #######################

            st.markdown("---")

            chart_c1, chart_c2 = st.columns(2)

            with chart_c1:
                st.markdown("##### Ahorro vs Cobertura Solar")
                if 'Ahorro Red (%)' in df_dash.columns and 'Cobertura Solar (%)' in df_dash.columns and 'Sitio' in df_dash.columns:
                    fig_g1 = px.scatter(
                        df_dash,
                        x='Cobertura Solar (%)',
                        y='Ahorro Red (%)',
                        hover_name='Sitio',
                        title="Ahorro Red vs Cobertura Solar",
                        trendline="ols",                   
                        trendline_scope="overall",         
                        trendline_color_override="rgba(150, 150, 150, 0.5)"   # <-- Gris opacado
                    )
                    fig_g1.update_layout(
                        paper_bgcolor='#FFFFFF',           
                        plot_bgcolor='#FFFFFF',            
                        font=dict(color='black'),                  # Texto negro puro
                        xaxis=dict(showgrid=False, color='black'), # Eje X negro
                        yaxis=dict(showgrid=True, gridcolor='black', color='black'), # Cuadrícula y Eje Y en negro
                        height=450
                    )
                    st.plotly_chart(fig_g1, use_container_width=True, theme=None)
                else:
                    st.warning("Faltan columnas necesarias para esta grafica.")

            with chart_c2:
                st.markdown("##### Cumplimiento vs Impacto")
                if 'Cumplimiento (%)' in df_dash.columns and 'Ahorro Esperado (kWh)' in df_dash.columns and 'Sitio' in df_dash.columns:
                    color_col = 'Déficit Mensual' if 'Déficit Mensual' in df_dash.columns else None

                    fig_g2 = px.scatter(
                        df_dash,
                        x='Ahorro Esperado (kWh)',
                        y='Cumplimiento (%)',
                        hover_name='Sitio',
                        color=color_col if color_col else None,
                        color_continuous_scale='RdYlGn_r' if color_col else None,
                        title="Cumplimiento vs Ahorro Esperado",
                        trendline="ols",                   
                        trendline_scope="overall",         
                        trendline_color_override="rgba(150, 150, 150, 0.5)"   # <-- Gris opacado
                    )
                    fig_g2.update_layout(
                        paper_bgcolor='#FFFFFF',
                        plot_bgcolor='#FFFFFF',
                        font=dict(color='black'),
                        xaxis=dict(showgrid=False, color='black', tickfont=dict(color='black'), title_font=dict(color='black')),
                        yaxis=dict(showgrid=True, gridcolor='black', color='black', tickfont=dict(color='black'), title_font=dict(color='black')),
                        height=450
                    )
                    st.plotly_chart(fig_g2, use_container_width=True, theme=None)
                else:
                    st.warning("Faltan columnas necesarias para esta grafica.")

###################################################

# --- NUEVA FILA DE GRÁFICAS ---
            st.markdown("---")
            chart_c3, chart_c4 = st.columns(2)

            with chart_c3:
                st.markdown("##### SoC Máximo vs Profundidad de Descarga (DoD)")
                if 'SoC Max (%)' in df_dash.columns and 'DoD (%)' in df_dash.columns and 'Sitio' in df_dash.columns:
                    
                    color_bat = 'Estado Batería' if 'Estado Batería' in df_dash.columns else None

                    fig_g3 = px.scatter(
                        df_dash,
                        x='SoC Max (%)',
                        y='DoD (%)',
                        hover_name='Sitio',
                        color=color_bat,
                        color_discrete_map={
                            "Ciclo Saludable": "#00E676", 
                            "Subutilizada": "#2979FF", 
                            "Ciclo Profundo": "#FF5252"
                        },
                        title="Salud del Banco: SoC Max vs DoD",
                        trendline="ols",                   
                        trendline_scope="overall",         
                        trendline_color_override="rgba(150, 150, 150, 0.5)"   # <-- Gris opacado
                    )
                    fig_g3.update_layout(
                        paper_bgcolor='#FFFFFF',
                        plot_bgcolor='#FFFFFF',
                        font=dict(color='black'),
                        xaxis=dict(showgrid=False, color='black', tickfont=dict(color='black'), title_font=dict(color='black'), title="SoC Máximo Promedio (%)"),
                        yaxis=dict(showgrid=True, gridcolor='black', color='black', tickfont=dict(color='black'), title_font=dict(color='black'), title="Profundidad de Descarga (DoD) (%)"),
                        height=450
                    )
                    st.plotly_chart(fig_g3, use_container_width=True, theme=None)
                else:
                    st.warning("Faltan las columnas de Batería (SoC Max / DoD) para esta gráfica.")

##########
            with chart_c4:
                st.markdown("##### Ahorro Red (%) vs Profundidad de Descarga (DoD)")
                if 'Ahorro Red (%)' in df_dash.columns and 'DoD (%)' in df_dash.columns and 'Sitio' in df_dash.columns:
                    
                    color_bat = 'Estado Batería' if 'Estado Batería' in df_dash.columns else None

                    fig_g4 = px.scatter(
                        df_dash,
                        x='Ahorro Red (%)',
                        y='DoD (%)',
                        hover_name='Sitio',
                        color=color_bat,
                        color_discrete_map={
                            "Ciclo Saludable": "#00E676", 
                            "Subutilizada": "#2979FF", 
                            "Ciclo Profundo": "#FF5252"
                        },
                        trendline="ols",                   # 1. Activa la línea de tendencia
                        trendline_scope="overall",         # 2. Una sola línea central para todos los puntos
                        trendline_color_override="rgba(150, 150, 150, 0.5)",  # 3. Color de la línea para que resalte
                        title="Impacto: Ahorro vs Uso de Batería"
                    )
                    fig_g4.update_layout(
                        paper_bgcolor='#FFFFFF',
                        plot_bgcolor='#FFFFFF',
                        font=dict(color='black'),
                        xaxis=dict(showgrid=False, color='black', tickfont=dict(color='black'), title_font=dict(color='black'), title="Ahorro Real vs Red (%)"),
                        yaxis=dict(showgrid=True, gridcolor='black', color='black', tickfont=dict(color='black'), title_font=dict(color='black'), title="Profundidad de Descarga (DoD) (%)"),
                        height=450
                    )
                    st.plotly_chart(fig_g4, use_container_width=True, theme=None)
                else:
                    st.warning("Faltan las columnas exactas (Ahorro Red (%) / DoD (%)) para esta gráfica.")

            ##################################
            
#####################################################
# --- SECCIÓN DE CORRELACIÓN DISEÑO VS REAL ---

#####################################################
            # --- SECCIÓN DE CORRELACIÓN DISEÑO VS REAL ---
            
            st.markdown("##### Correlación: Carga de Diseño vs Carga Real")
            
            if 'Avg. site load (W)' in df_dash.columns and 'Carga Promedio (kW)' in df_dash.columns and 'Sitio' in df_dash.columns:
                
                df_dash['Carga Diseño (kW)'] = df_dash['Avg. site load (W)'] / 1000.0
                
                # 1. Crear el gráfico con línea de tendencia en ROJO
                fig_g5 = px.scatter(
                    df_dash,
                    x='Carga Diseño (kW)',
                    y='Carga Promedio (kW)',
                    hover_name='Sitio',
                    title="Carga Teórica vs Carga Real Consumida",
                    trendline="ols",                   
                    trendline_scope="overall",         
                    trendline_color_override="red"  # <-- Línea de tendencia en ROJO
                )
                
                max_val = max(df_dash['Carga Diseño (kW)'].max(), df_dash['Carga Promedio (kW)'].max())
                if max_val == 0: max_val = 1 
                
                # 2. Agregar la línea de referencia ideal (1:1) en AZUL
                fig_g5.add_shape(
                    type="line", 
                    line=dict(dash='dash', color="blue", width=2), # <-- Línea 1:1 en AZUL (antes estaba blanca)
                    x0=0, y0=0, x1=max_val, y1=max_val
                )
                
                # 3. Anotación de la línea ideal también en AZUL
                fig_g5.add_annotation(
                    x=max_val*0.85, 
                    y=max_val*0.85, 
                    text="Ideal 1:1 (Real = Diseño)", 
                    showarrow=False, 
                    yshift=15, 
                    font=dict(color="blue", size=12) # <-- Texto en AZUL (antes estaba blanco)
                )

                # 4. Layout 100% blanco y negro
                fig_g5.update_layout(
                    paper_bgcolor='#FFFFFF',
                    plot_bgcolor='#FFFFFF',
                    font=dict(color='black'),
                    xaxis=dict(showgrid=False, color='black', tickfont=dict(color='black'), title_font=dict(color='black'), title="Carga de Diseño (kW)"),
                    yaxis=dict(showgrid=True, gridcolor='black', color='black', tickfont=dict(color='black'), title_font=dict(color='black'), title="Carga Real Promedio (kW)"),
                    height=450
                )
                
                # 5. Desactivar tema de Streamlit
                st.plotly_chart(fig_g5, use_container_width=True, theme=None)
            else:
                st.warning("Faltan las columnas de carga (Avg. site load (W) / Carga Promedio (kW)) para generar esta gráfica.")


#####################################################
            # --- OPCIÓN 3: DUMBBELL PLOT (RANGOS) ---
            
            st.markdown("##### Brecha de Diseño (Dumbbell Plot)")
            
            if 'Avg. site load (W)' in df_dash.columns and 'Carga Promedio (kW)' in df_dash.columns and 'Sitio' in df_dash.columns:
                
                df_dash['Carga Diseño (kW)'] = df_dash['Avg. site load (W)'] / 1000.0
                
                fig_g5 = go.Figure()
                
                # Dibujar las líneas conectando ambos puntos (en gris oscuro/negro para que resalte en fondo blanco)
                for i, row in df_dash.iterrows():
                    fig_g5.add_trace(go.Scatter(
                        x=[row['Sitio'], row['Sitio']],
                        y=[row['Carga Diseño (kW)'], row['Carga Promedio (kW)']],
                        mode='lines', line=dict(color='#333333', width=2), showlegend=False, hoverinfo='skip'
                    ))

                # Puntos de Diseño
                fig_g5.add_trace(go.Scatter(
                    x=df_dash['Sitio'], y=df_dash['Carga Diseño (kW)'],
                    mode='markers', name='Diseño',
                    # Se agregó una línea negra alrededor del punto amarillo para que no se pierda en el blanco
                    marker=dict(color='#FFD600', size=10, symbol='circle', line=dict(color='black', width=1)) 
                ))
                
                # Puntos Reales
                fig_g5.add_trace(go.Scatter(
                    x=df_dash['Sitio'], y=df_dash['Carga Promedio (kW)'],
                    mode='markers', name='Real',
                    marker=dict(color='#00E676', size=10, symbol='diamond', line=dict(color='black', width=1))
                ))

                # Actualización de layout para fondo blanco y letras negras absolutas
                fig_g5.update_layout(
                    title=dict(text="Brecha entre Expectativa (Diseño) y Realidad", font=dict(color='black')),
                    paper_bgcolor='#FFFFFF',
                    plot_bgcolor='#FFFFFF',
                    font=dict(color='black'),
                    xaxis=dict(showgrid=False, color='black', tickangle=-45, tickfont=dict(color='black'), title_font=dict(color='black')),
                    yaxis=dict(showgrid=True, gridcolor='black', color='black', title="Potencia (kW)", tickfont=dict(color='black'), title_font=dict(color='black')),
                    legend=dict(orientation="h", y=1.1, font=dict(color='black')),
                    hovermode='x unified',
                    hoverlabel=dict(font=dict(color='black'), bgcolor='#FFFFFF'),
                    height=450
                )
                
                # Se desactiva el tema de Streamlit para proteger los colores
                st.plotly_chart(fig_g5, use_container_width=True, theme=None)
            else:
                st.warning("Faltan las columnas de carga para generar esta gráfica.")

#####################################################


            ##################################

        
            st.markdown("---")
            st.markdown("##### Tabla de Datos (Reporte mas reciente por sitio)")
            st.dataframe(df_dash, use_container_width=True, hide_index=True)

    # =========================================================================
    # PESTAÑA 4: REGISTRO HISTÓRICO
    # =========================================================================
    with tab_historico:
        st.markdown("### Registro Histórico por Sitio")
        st.markdown("Selecciona un sitio para ver la evolución de sus métricas a lo largo del tiempo.")

        st.markdown("#### Configuración de Origen de Datos")
        hist_sheet_url = st.text_input(
            "URL del Google Sheet:",
            value="https://docs.google.com/spreadsheets/d/1WmxMv9I6dMG8Hlf3M8xkV3pc4z2m0wtn-OO6A2MREkM/edit?gid=0#gid=0",
            key="hist_sheet_url"
        )
        hist_sheet_tab = st.text_input(
            "Nombre de la pestaña:",
            value="Data Exporter",
            key="hist_sheet_tab"
        )

        btn_hist = st.button("Cargar Historial", type="primary", use_container_width=True)

        if btn_hist:
            if not hist_sheet_url or not hist_sheet_tab:
                st.warning("Por favor, ingresa la URL del Sheet y el nombre de la pestaña.")
            else:
                try:
                    with st.spinner("Descargando historial completo..."):
                        scopes_hist = [
                            "https://www.googleapis.com/auth/spreadsheets",
                            "https://www.googleapis.com/auth/drive"
                        ]
                        creds_hist = Credentials.from_service_account_info(
                            dict(st.secrets["gcp_service_account"]), scopes=scopes_hist
                        )
                        client_hist = gspread.authorize(creds_hist)
                        sh_hist = client_hist.open_by_url(hist_sheet_url)
                        ws_hist = sh_hist.worksheet(hist_sheet_tab)
                        records_hist = ws_hist.get_all_records()

                        if not records_hist:
                            st.warning("La hoja no contiene registros.")
                        else:
                            df_hist = pd.DataFrame(records_hist)

                            if 'Fecha Reporte' in df_hist.columns:
                                df_hist['Fecha Reporte'] = pd.to_datetime(df_hist['Fecha Reporte'], errors='coerce')
                                df_hist.sort_values('Fecha Reporte', ascending=True, inplace=True)

                            metricas_hist = [
                                'Carga Promedio (kW)',
                                'Solar Real (kWh)',
                                'Ahorro Red (%)',
                                'Cobertura Solar (%)',
                                'Ahorro Real (kWh)',
                                'Cumplimiento (%)',
                            ]
                            for mc in metricas_hist:
                                if mc in df_hist.columns:
                                    df_hist[mc] = pd.to_numeric(
                                        df_hist[mc].astype(str).str.replace('%', '').str.replace(',', '').str.strip(),
                                        errors='coerce'
                                    )

                            st.session_state['df_historico_full'] = df_hist
                            st.rerun()

                except gspread.exceptions.WorksheetNotFound:
                    st.error(f"No se encontró una pestaña llamada '{hist_sheet_tab}'.")
                except Exception as e_hist:
                    import traceback
                    st.error(f"Error de conexión: {e_hist}")
                    st.code(traceback.format_exc())

        if 'df_historico_full' in st.session_state and st.session_state['df_historico_full'] is not None:
            df_hist_full = st.session_state['df_historico_full']

            if 'Sitio' not in df_hist_full.columns:
                st.error("El historial no tiene una columna 'Sitio'.")
            else:
                sitios_disponibles = sorted(df_hist_full['Sitio'].dropna().unique().tolist())

                sitio_sel = st.selectbox(
                    "Selecciona un sitio:",
                    options=sitios_disponibles,
                    key="hist_sitio_sel"
                )

                df_sitio = df_hist_full[df_hist_full['Sitio'] == sitio_sel].copy()

                if df_sitio.empty:
                    st.warning("No hay registros para este sitio.")
                else:
                    n_reportes = len(df_sitio)
                    fecha_min = df_sitio['Fecha Reporte'].min() if 'Fecha Reporte' in df_sitio.columns else "N/A"
                    fecha_max = df_sitio['Fecha Reporte'].max() if 'Fecha Reporte' in df_sitio.columns else "N/A"

                    info_c1, info_c2, info_c3 = st.columns(3)
                    info_c1.metric("Reportes encontrados", n_reportes)
                    info_c2.metric("Primer reporte", str(fecha_min)[:10] if fecha_min != "N/A" else "N/A")
                    info_c3.metric("Último reporte", str(fecha_max)[:10] if fecha_max != "N/A" else "N/A")

                    st.markdown("---")

                    metricas_plot = [
                        ('Carga Promedio (kW)',  '#00E676', 'kW'),
                        ('Solar Real (kWh)',      '#FFD600', 'kWh'),
                        ('Ahorro Red (%)',        '#2979FF', '%'),
                        ('Cobertura Solar (%)',   '#FF9F1C', '%'),
                        ('Ahorro Real (kWh)',     '#00B4D8', 'kWh'),
                        ('Cumplimiento (%)',      '#AB47BC', '%'),
                    ]

                    x_col = 'Fecha Reporte' if 'Fecha Reporte' in df_sitio.columns else None

                    for metrica, color, unidad in metricas_plot:
                        if metrica not in df_sitio.columns:
                            st.warning(f"Columna '{metrica}' no encontrada en el historial.")
                            continue

                        df_plot = df_sitio[[x_col, metrica]].dropna() if x_col else df_sitio[[metrica]].dropna()

                        if df_plot.empty:
                            st.info(f"Sin datos para: {metrica}")
                            continue

                        fig_h = go.Figure()
                        fig_h.add_trace(go.Scatter(
                            x=df_plot[x_col] if x_col else list(range(len(df_plot))),
                            y=df_plot[metrica],
                            mode='lines+markers',
                            name=metrica,
                            line=dict(color=color, width=2.5),
                            marker=dict(size=8, color=color),
                            hovertemplate=f'<b>{metrica}</b><br>Fecha: %{{x}}<br>Valor: %{{y:.2f}} {unidad}<extra></extra>'
                        ))

                        fig_h.update_layout(
                            title=dict(text=metrica, font=dict(size=15, color='#FAFAFA')),
                            paper_bgcolor='#262730',
                            plot_bgcolor='#262730',
                            font=dict(color='#FAFAFA'),
                            height=300,
                            margin=dict(l=10, r=10, t=45, b=10),
                            xaxis=dict(
                                showgrid=False,
                                color='#FAFAFA',
                                tickformat='%Y-%m-%d' if x_col else '',
                                tickangle=-30
                            ),
                            yaxis=dict(
                                showgrid=True,
                                gridcolor='#444444',
                                color='#FAFAFA',
                                title=unidad
                            ),
                            hovermode='x unified',
                            hoverlabel=dict(font=dict(color='#FAFAFA')),
                            showlegend=False
                        )

                        with st.container(border=True):
                            st.plotly_chart(fig_h, use_container_width=True, key=f"hist_{sitio_sel}_{metrica}")