"""
AllAboutTri.AI — lista de posts recentes com hashtags de triathlon, em português,
para o Tiago abrir, seguir e comentar à mão (a API não segue ninguém).

Uso: HASHTAGS="ironman,triathlon,triatlo" MAX=70 python publicador/hashtags.py
Imprime um JSON entre ===POSTS=== e ===FIM=== com permalink, legenda, data,
curtidas e comentários. A Meta limita a 30 hashtags diferentes a cada 7 dias.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish import IG_USER, TOKEN, GraphError, graph  # noqa: E402

PT = re.compile(r"\b(não|nao|você|voce|treino|prova|hoje|muito|pra|para|com|mais|meu|minha|foi|ção|obrigad[oa]|semana|corrida|natação|pedal|bike|brasil)\b|ção|ões|ã", re.I)
# português de Portugal, espanhol e anúncios de venda ficam de fora
PT_PT = re.compile(r"\b(tu|teu|tua|contigo|queres|paras|dizes|ti próprio|fazes|estás)\b", re.I)
ES = re.compile(r"\b(necesitas|bicicleta de|entrenamiento|carrera de|nosotros|también|está listo)\b", re.I)
ANUNCIO = re.compile(r"à venda|a venda|vendo\b|R\$\s?\d|ref\.\s?\d|tamanho [0-9ML]|link na bio para comprar|cupom", re.I)
FIELDS = "id,caption,permalink,timestamp,media_type,like_count,comments_count"


def is_pt(text):
    t = text or ""
    return len(PT.findall(t)) >= 3 and not PT_PT.search(t) and not ES.search(t) and not ANUNCIO.search(t)


def own_ids():
    ids, url, params = set(), f"{IG_USER}/media", {"fields": "id", "limit": 100}
    try:
        ids.update(m["id"] for m in graph("GET", url, params).get("data", []))
    except GraphError:
        pass
    return ids


def main():
    tags = [t.strip().lstrip("#").lower() for t in os.environ.get("HASHTAGS", "ironman,triathlon").split(",") if t.strip()]
    limit = int(os.environ.get("MAX", "70"))
    seen, out, log = set(), [], []
    mine = own_ids()
    for tag in tags:
        try:
            hid = graph("GET", "ig_hashtag_search", {"user_id": IG_USER, "q": tag})["data"][0]["id"]
        except (GraphError, IndexError, KeyError) as e:
            log.append(f"#{tag}: busca falhou: {str(e)[:200]}")
            continue
        for edge in ("recent_media",):
            data, after = [], None
            for _ in range(int(os.environ.get("PAGINAS", "3"))):
                params = {"user_id": IG_USER, "fields": FIELDS, "limit": 50}
                if after:
                    params["after"] = after
                try:
                    r = graph("GET", f"{hid}/{edge}", params)
                except GraphError as e:
                    log.append(f"#{tag} {edge}: {str(e)[:200]}")
                    break
                data += r.get("data", [])
                after = (r.get("paging") or {}).get("cursors", {}).get("after")
                if not after:
                    break
            data = [m for m in data if m.get("id") not in mine]
            pt = [m for m in data if is_pt(m.get("caption"))]
            log.append(f"#{tag} {edge}: {len(data)} posts, {len(pt)} em português")
            for m in pt:
                if m["permalink"] in seen:
                    continue
                seen.add(m["permalink"])
                out.append({"hashtag": tag, "origem": edge, "link": m["permalink"], "data": (m.get("timestamp") or "")[:10],
                            "curtidas": m.get("like_count"), "comentarios": m.get("comments_count"),
                            "legenda": (m.get("caption") or "").replace("\n", " ")[:160]})
    out.sort(key=lambda x: (x["data"], (x["curtidas"] or 0) + 3 * (x["comentarios"] or 0)), reverse=True)
    out = out[:limit]
    print("\n".join(log), file=sys.stderr)
    if os.environ.get("ISSUE_FILE"):
        Path(os.environ["ISSUE_FILE"]).write_text(issue_body(out), encoding="utf-8")
    print("===POSTS===")
    print(json.dumps(out, ensure_ascii=False))
    print("===FIM===")


def issue_body(posts):
    lines = ["@tgolessa, a lista de hoje: posts recentes em português com hashtags de triathlon. "
             "Abra o link, siga quem fizer sentido e comente nos melhores. "
             "Sugestão: espalhe os follows ao longo do dia; muitos de uma vez fazem o Instagram travar a conta.", ""]
    for p in posts:
        leg = p["legenda"][:110].replace("|", "/").replace("[", "(").replace("]", ")")
        lines.append(f'- [ ] [abrir]({p["link"]}) · #{p["hashtag"]} · {p["data"][8:10]}/{p["data"][5:7]} · '
                     f'{p["curtidas"] if p["curtidas"] is not None else "-"} curtidas · {p["comentarios"]} coment. · _{leg}_')
    lines += ["", f"{len(posts)} posts. Lista gerada por `publicador/hashtags.py` (só leitura: nada é seguido automaticamente)."]
    return "\n".join(lines)


if __name__ == "__main__":
    if not TOKEN or not IG_USER:
        sys.exit("Faltam IG_ACCESS_TOKEN e/ou IG_USER_ID.")
    main()
