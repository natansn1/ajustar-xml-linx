import streamlit as st
import xml.etree.ElementTree as ET
from xml.dom import minidom
import io
import zipfile
from PIL import Image

# 1. Configuração da Página
st.set_page_config(
    page_title="Validador XML - Natan", 
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. Cores Fixas - Dark Mode Permanente
bg_color = "#0e1117"
text_color = "#fafafa"
card_bg = "#f0f2f6"
logo_file = 'logolinx.png'

# 3. CSS para ocultar menus e fixar o visual escuro
st.markdown(f"""
    <style>
    header, footer, #MainMenu {{visibility: hidden !important;}}
    .stDeployButton {{display:none !important;}}
    
    .stApp {{
        background-color: {bg_color};
        color: {text_color};
    }}

    .stDownloadButton>button {{
        width: 100%;
        background-color: #28a745 !important;
        color: white !important;
    }}

    /* Centralização da Logo */
    [data-testid="stImage"] {{
        display: flex !important;
        justify-content: center !important;
    }}

    /* Rodapé Personalizado */
    .custom-footer {{
        position: fixed;
        left: 0; bottom: 0; width: 100%;
        text-align: center; padding: 10px;
        font-size: 12px; color: #6c757d;
    }}
    </style>
    <div class="custom-footer">© 2026 | Developed by Natan</div>
    """, unsafe_allow_html=True)

# 4. Exibição da Logo
try:
    logo = Image.open(logo_file)
    c1, c2, c3 = st.columns([1, 0.4, 1])
    with c2:
        st.image(logo, use_container_width=True)
except:
    st.error(f"Erro: Certifique-se de que {logo_file} está na pasta.")

st.markdown("<h1 style='text-align: center;'>Corretor de Estrutura de Cartão</h1>", unsafe_allow_html=True)

# --- LÓGICA DE PROCESSAMENTO XML ---
NS = {'ns': 'http://www.portalfiscal.inf.br/nfe'}
ET.register_namespace('', "http://www.portalfiscal.inf.br/nfe")

def format_xml(element):
    raw_xml = ET.tostring(element, encoding='utf-8')
    reparsed = minidom.parseString(raw_xml)
    xml_str = reparsed.toprettyxml(indent="  ")
    return xml_str.replace('<?xml version="1.0" ?>', '').replace(' xmlns="http://www.portalfiscal.inf.br/nfe"', '').strip()

uploaded_files = st.file_uploader("Arraste os arquivos XML aqui", type="xml", accept_multiple_files=True)

if uploaded_files:
    ajustados_zip = io.BytesIO()
    arquivos_para_zip = []
    
    for uploaded_file in uploaded_files:
        try:
            tree = ET.parse(uploaded_file)
            root = tree.getroot()
            vNF_elem = root.find(".//ns:vNF", NS)
            valor_nota = vNF_elem.text if vNF_elem is not None else "0.00"
            pag_elem = root.find(".//ns:pag", NS)
            
            if pag_elem is not None:
                xml_antes = format_xml(pag_elem)
                houve_alteracao = False
                for detPag in pag_elem.findall("ns:detPag", NS):
                    tPag_elem = detPag.find("ns:tPag", NS)
                    if tPag_elem is not None and tPag_elem.text in ["03", "04"]:
                        tipo = tPag_elem.text
                        for child in list(detPag): detPag.remove(child)
                        ET.SubElement(detPag, "indPag").text = "1"
                        ET.SubElement(detPag, "tPag").text = tipo
                        ET.SubElement(detPag, "vPag").text = valor_nota
                        card = ET.SubElement(detPag, "card")
                        ET.SubElement(card, "tpIntegra").text = "2"
                        ET.SubElement(card, "CNPJ").text = "01027058000191"
                        ET.SubElement(card, "tBand").text = "99"
                        ET.SubElement(card, "cAut").text = "000000"
                        houve_alteracao = True
                
                if houve_alteracao:
                    with st.expander(f"✅ {uploaded_file.name} - Ajustado"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.caption("ORIGINAL")
                            st.code(xml_antes, language="xml")
                        with col2:
                            st.caption("CORRIGIDO")
                            st.code(format_xml(pag_elem), language="xml")
                        
                        out = io.BytesIO()
                        tree.write(out, encoding="utf-8", xml_declaration=True)
                        xml_data = out.getvalue()
                        st.download_button(label="Baixar XML Corrigido", data=xml_data, file_name=f"FIX_{uploaded_file.name}", key=uploaded_file.name)
                        arquivos_para_zip.append((f"FIX_{uploaded_file.name}", xml_data))
                else:
                    st.warning(f"ℹ️ {uploaded_file.name}: Sem tags de cartão tpag 03 ou 04).")
        except:
            st.error(f"Erro no arquivo {uploaded_file.name}")

    if arquivos_para_zip:
        st.divider()
        with zipfile.ZipFile(ajustados_zip, "w") as zf:
            for nome, dado in arquivos_para_zip:
                zf.writestr(nome, dado)
        st.download_button(label="📥 BAIXAR TODOS OS CORRIGIDOS (.ZIP)", data=ajustados_zip.getvalue(), file_name="Pacote_XML_Ajustado.zip", use_container_width=True)