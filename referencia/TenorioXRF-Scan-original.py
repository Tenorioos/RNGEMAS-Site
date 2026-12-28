
import matplotlib.pyplot as plt
import re
import os
import glob
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from PIL import Image
import datetime

def configurar_estilo():
    """Configura o estilo visual dos gráficos."""
    try:
        plt.style.use('seaborn-v0_8')
    except:
        plt.style.use('ggplot')
    plt.rcParams.update({
        'font.family': 'sans-serif',
        'axes.titlesize': 14,
        'axes.labelsize': 12,
        'axes.titleweight': 'bold'
    })

def encontrar_arquivos():
    """Localiza os arquivos TXT e o logo no diretório."""
    try:
        arquivos_txt = sorted(glob.glob("*.txt"))  # Pega todos os arquivos A*.txt
        if not arquivos_txt:
            raise FileNotFoundError("Nenhum arquivo .txt encontrado.")
        
        # Busca flexível por arquivos de logo
        logos = [f for f in glob.glob("*logo*.*") 
                if f.lower().endswith(('.png', '.jpg', '.jpeg')) 
                and "nr_gems" in f.lower()]
        logo_path = logos[0] if logos else None
        return arquivos_txt, logo_path
    except Exception as e:
        raise FileNotFoundError(f"Erro ao buscar arquivos: {str(e)}")

def processar_dados(arquivo_txt):
    """Extrai os dados de composição química do arquivo."""
    with open(arquivo_txt, 'r', encoding='utf-8', errors='ignore') as f:
        conteudo = f.readlines()

    dados = {}
    capturando = False
    
    for linha in conteudo:
        # Verifica o início da seção de resultados quantitativos
        if "Quantitative Result" in linha:
            capturando = True
            continue
        
        if capturando:
            # Verifica o fim da seção
            if "------" in linha and len(dados) > 0:
                break
            
            # Padrão para linhas de elementos químicos
            if match := re.match(r"^([A-Za-z]+)\s+([\d,\.]+)\s*%", linha.strip()):
                elemento = match.group(1)
                percentual = float(match.group(2).replace(",", "."))
                dados[elemento] = percentual
    
    if not dados:
        raise ValueError(f"Dados de composição química não encontrados em {os.path.basename(arquivo_txt)}")
    
    return dados

def criar_pasta_resultados():
    """Cria a pasta FRX-EDX-720 se não existir."""
    pasta_resultados = "FRX-EDX-720"
    if not os.path.exists(pasta_resultados):
        os.makedirs(pasta_resultados)
        print(f"✔ Pasta '{pasta_resultados}' criada com sucesso")
    return pasta_resultados

def criar_grafico_individual(dados, nome_amostra, logo_path=None):
    """Cria um gráfico de barras para uma única amostra."""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Ordena elementos por porcentagem (decrescente)
    elementos = sorted(dados.keys(), key=lambda x: dados[x], reverse=True)
    percentuais = [dados[e] for e in elementos]
    
    # Gráfico de barras
    barras = ax.bar(elementos, percentuais, color='#1f77b4', alpha=0.8)
    
    # Adiciona valores nas barras
    for bar in barras:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.2f}%', ha='center', va='bottom', fontsize=9)
    
    # Configurações do gráfico
    ax.set_ylim(0, max(percentuais) * 1.15)
    ax.set_xticks(range(len(elementos)))
    ax.set_xticklabels(elementos, rotation=45, ha='right')
    ax.grid(axis='y', linestyle=':', alpha=0.4)
    
    # Título e rótulos
    data_hora = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    ax.set_title(f"COMPOSIÇÃO QUÍMICA - {nome_amostra}\nGerado em: {data_hora}", pad=20)
    ax.set_ylabel('Porcentagem (%)')
    
    # Adicionar logo
    if logo_path:
        try:
            img = Image.open(logo_path)
            img.thumbnail((100, 100), Image.Resampling.LANCZOS)
            
            imagebox = OffsetImage(img, zoom=1)
            ab = AnnotationBbox(imagebox, 
                              (0.98, 0.98),  
                              frameon=False, 
                              box_alignment=(1, 1),
                              pad=0,
                              xycoords='axes fraction')
            ax.add_artist(ab)
        except Exception as e:
            print(f"AVISO: Erro ao carregar logo - {e}")
    
    plt.tight_layout()
    return fig

def salvar_graficos_individuais(todos_dados, pasta_resultados, logo_path=None):
    """Salva um gráfico individual para cada amostra."""
    for nome_amostra, dados in todos_dados.items():
        try:
            fig = criar_grafico_individual(dados, nome_amostra, logo_path)
            
            # Salva em PNG e PDF
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            caminho_base = os.path.join(pasta_resultados, f"{nome_amostra}_COMPOSICAO_{timestamp}")
            
            fig.savefig(f"{caminho_base}.png", dpi=300, bbox_inches='tight')
            fig.savefig(f"{caminho_base}.pdf", dpi=300, bbox_inches='tight')
            plt.close(fig)
            
            print(f"✔ Gráfico salvo para {nome_amostra}")
        except Exception as e:
            print(f"❌ Erro ao salvar gráfico para {nome_amostra}: {str(e)}")

def main():
    """Fluxo principal de execução."""
    configurar_estilo()
    
    try:
        # Criar pasta para resultados
        pasta_resultados = criar_pasta_resultados()
        
        # Encontrar e processar todos os arquivos TXT
        arquivos_txt, logo_path = encontrar_arquivos()
        
        # Processar todos os arquivos
        todos_dados = {}
        for arquivo in arquivos_txt:
            nome_amostra = os.path.splitext(os.path.basename(arquivo))[0]
            try:
                dados = processar_dados(arquivo)
                todos_dados[nome_amostra] = dados
                print(f"✔ {nome_amostra} processada com sucesso")
            except Exception as e:
                print(f"❌ Erro ao processar {nome_amostra}: {str(e)}")
        
        if not todos_dados:
            raise ValueError("Nenhum dado válido encontrado para gerar gráficos.")
        
        # Criar e salvar gráficos individuais
        salvar_graficos_individuais(todos_dados, pasta_resultados, logo_path)
        
    except Exception as e:
        print(f"\n❌ Erro: {e}")
    finally:
        input("\nPressione Enter para finalizar...")

if __name__ == "__main__":
    main()