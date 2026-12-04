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
FIELDS = "id,caption,permalink,timestamp,media_type,like_count,comments_count"


def is_pt(text):
    return len(PT.findall(text or "")) >= 3


def main():
    tags = [t.strip().lstrip("#").lower() for t in os.environ.get("HASHTAGS", "ironman,triathlon").split(",") if t.strip()]
    limit = int(os.environ.get("MAX", "70"))
    seen, out, log = set(), [], []
    for tag in tags:
        try:
            hid = graph("GET", "ig_hashtag_search", {"user_id": IG_USER, "q": tag})["data"][0]["id"]
        except (GraphError, IndexError, KeyError) as e:
            log.append(f"#{tag}: busca falhou: {str(e)[:200]}")
            continue
        for edge in ("recent_media", "top_media"):
            try:
                data = graph("GET", f"{hid}/{edge}", {"user_id": IG_USER, "fields": FIELDS, "limit": 50}).get("data", [])
            except GraphError as e:
                log.append(f"#{tag} {edge}: {str(e)[:200]}")
                continue
            pt = [m for m in data if is_pt(m.get("caption"))]
            log.append(f"#{tag} {edge}: {len(data)} posts, {len(pt)} em português")
            for m in pt:
                if m["permalink"] in seen:
                    continue
                seen.add(m["permalink"])
                out.append({"hashtag": tag, "origem": edge, "link": m["permalink"], "data": (m.get("timestamp") or "")[:10],
                            "curtidas": m.get("like_count"), "comentarios": m.get("comments_count"),
                            "legenda": (m.get("caption") or "").replace("\n", " ")[:160]})
    out.sort(key=lambda x: x["data"], reverse=True)
    print("\n".join(log), file=sys.stderr)
    print("===POSTS===")
    print(json.dumps(out[:limit], ensure_ascii=False))
    print("===FIM===")


if __name__ == "__main__":
    if not TOKEN or not IG_USER:
        sys.exit("Faltam IG_ACCESS_TOKEN e/ou IG_USER_ID.")
    main()
