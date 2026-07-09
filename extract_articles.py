import json
import re
from dotenv import load_dotenv
import os
 
load_dotenv()
 
RAW_DATA_PATH = os.environ["RAW_DATA_PATH"]
 
 
def get_level_label(title):
    match = re.match(r"^(Livre|Titre|Chapitre|Section|Sous-section)", title.strip())
    return match.group(1) if match else "Section"
 
 
def extract_articles(node, current_section_path=None):
    if current_section_path is None:
        current_section_path = []
 
    articles = []
    node_type = node.get("type")
    d = node["data"]
 
    if node_type == "article":
        articles.append({
            "id": d.get("id"),
            "cid": d.get("cid"),
            "num": d.get("num"),
            "etat": d.get("etat"),
            "texte": d.get("texte"),
            "dateDebut": d.get("dateDebut"),
            "dateFin": d.get("dateFin"),
            "nota": d.get("nota"),
            "section_path": " > ".join(current_section_path)
        })
    else:
        # section ou code : on descend, en gardant le fil des titres traversés
        title = d.get("title", "").strip()
        new_path = current_section_path + [title] if title else current_section_path
        for child in node.get("children", []):
            articles.extend(extract_articles(child, new_path))
 
    return articles
 
 
if __name__ == "__main__":
    with open(RAW_DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)
 
    all_articles = extract_articles(data)
    print(f"{len(all_articles)} articles trouvés")
    print(all_articles[0])
 
    # Aperçu du filtrage en vigueur
    en_vigueur = [a for a in all_articles if a["etat"] == "VIGUEUR"]
    print(f"{len(en_vigueur)} articles en vigueur sur {len(all_articles)}")