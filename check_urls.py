#!/usr/bin/env python3
"""Vérifie les domaines des listes (jeux, messageries, réseaux sociaux) et repère
ceux qui n'existent plus.

Un domaine n'est considéré comme mort que s'il est INEXISTANT dans le DNS
(réponse NXDOMAIN) sur deux résolveurs publics indépendants, et ce à deux
passages successifs. Un site qui bloque les robots, répond lentement ou
renvoie une erreur HTTP est donc conservé : il existe toujours.

Les résolveurs publics sont interrogés directement (UDP 53), pour que le test
ne soit pas faussé par un filtrage local (AdGuard Home, pare-feu DNS…), qui
ferait passer les domaines bloqués pour morts.

Seul le fichier domaines.txt de la catégorie est modifié ; la liste AdGuard et
le profil Apple sont ensuite régénérés par domains.py.

Usage :
  ./check_urls.py            # vérifie toutes les catégories, ne modifie rien
  ./check_urls.py --apply    # vérifie, demande confirmation, supprime,
                             # puis régénère la liste AdGuard et le .mobileconfig
  ./check_urls.py --categorie jeux        # une seule catégorie
  ./check_urls.py --restore jeux/restore_candidates.txt [--apply]
                             # re-teste des domaines retirés et réintègre ceux
                             # qui existent encore (catégorie jeux par défaut)
Options : --workers N (défaut 50), --resolvers 1.1.1.1 9.9.9.9
Aucune dépendance : Python 3 seul (macOS ou Linux).
"""
import argparse, random, re, socket, struct, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import domains

HERE = domains.HERE

NOERROR, NXDOMAIN = 0, 3
UNKNOWN = -1                      # délai dépassé, SERVFAIL, réseau… => on garde


def host_of(entry):
    """'nick.com/games' -> 'nick.com' ; 'https://x.fr/a' -> 'x.fr'."""
    e = re.sub(r"^[a-z]+://", "", entry.strip().lower())
    return e.split("/")[0].split("#")[0].split(":")[0].strip(".")


def query_rcode(name, server, timeout=3.0):
    """Envoie une requête DNS SOA minimale et renvoie le code de réponse."""
    try:
        labels = name.encode("idna").split(b".")
    except UnicodeError:
        return UNKNOWN
    qid = random.randint(0, 0xFFFF)
    packet = struct.pack(">HHHHHH", qid, 0x0100, 1, 0, 0, 0)          # RD=1
    packet += b"".join(bytes([len(l)]) + l for l in labels if l) + b"\x00"
    packet += struct.pack(">HH", 6, 1)                                  # SOA, IN
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        try:
            s.sendto(packet, (server, 53))
            while True:
                data, _ = s.recvfrom(4096)
                if len(data) >= 4 and struct.unpack(">H", data[:2])[0] == qid:
                    return struct.unpack(">H", data[2:4])[0] & 0x000F
        except OSError:
            return UNKNOWN


def status(name, resolvers):
    """'dead' seulement si TOUS les résolveurs répondent NXDOMAIN."""
    codes = []
    for server in resolvers:
        code = UNKNOWN
        for _ in range(2):                       # 2 essais par résolveur
            code = query_rcode(name, server)
            if code != UNKNOWN:
                break
        codes.append(code)
    if all(c == NXDOMAIN for c in codes):
        return "dead"
    if any(c == NOERROR for c in codes):
        return "alive"
    return "unknown"


def scan(names, resolvers, workers, label):
    results, done = {}, 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for name, st in zip(names, pool.map(lambda n: status(n, resolvers), names)):
            results[name] = st
            done += 1
            if done % 250 == 0 or done == len(names):
                print(f"  {label} : {done}/{len(names)}", file=sys.stderr)
    return results


def remove_entries(cat, entries, dead_hosts):
    """Retire de la source, par correspondance EXACTE du domaine, les entrées
    mortes, puis régénère les listes. Renvoie le nombre d'entrées retirées."""
    kept = [e for e in entries if host_of(e) not in dead_hosts]
    domains.build(cat, kept)
    return len(entries) - len(kept)


def restore(cat, candidates_file, a):
    """Re-teste des domaines retirés et remet dans les listes ceux qui existent."""
    current = domains.load_or_exit(cat)
    present = {host_of(e) for e in current}
    entries, seen = [], set()
    for l in Path(candidates_file).read_text(encoding="utf-8").splitlines():
        if l.startswith("#") or not l.strip():
            continue
        e, err = domains.normalize(l.split("\t")[0])
        if err:                                  # entrée corrompue : ignorée
            continue
        h = host_of(e)
        if h not in present and e not in seen:
            seen.add(e); entries.append(e)
    hosts = sorted({host_of(e) for e in entries})
    print(f"🔎 {len(hosts)} domaines candidats à la réintégration…")
    res = scan(hosts, a.resolvers, a.workers, "test")
    alive = [e for e in entries if res[host_of(e)] == "alive"]
    n_dead = sum(1 for h in hosts if res[h] == "dead")
    n_unk = sum(1 for h in hosts if res[h] == "unknown")
    report = HERE / f"restored_domains_{cat.key}_{date.today().isoformat()}.txt"
    report.write_text("\n".join(alive) + ("\n" if alive else ""), encoding="utf-8")
    print(f"\n✅ {len(alive)} existent encore, ❌ {n_dead} inexistants, "
          f"❔ {n_unk} sans réponse. Liste : {report.name}")
    if not alive or not a.apply:
        if alive:
            print("Aucune modification. Relancez avec --apply pour les réintégrer.")
        return
    if not a.yes and input(f"\nRéintégrer ces {len(alive)} domaines ? [o/N] ").strip().lower() not in ("o", "oui", "y", "yes"):
        print("Annulé, rien n'a été modifié.")
        return
    print(f"➕ {len(alive)} domaines réintégrés dans {domains.rel(cat.source)}.")
    domains.build(cat, current + alive)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true",
                    help="appliquer les changements (après confirmation)")
    ap.add_argument("--restore", metavar="FICHIER",
                    help="re-tester des domaines retirés et réintégrer ceux qui existent")
    ap.add_argument("--categorie", choices=list(domains.CATEGORIES),
                    help="catégorie à traiter (défaut : toutes ; jeux avec --restore)")
    ap.add_argument("--yes", action="store_true", help="ne pas demander de confirmation")
    ap.add_argument("--workers", type=int, default=50)
    ap.add_argument("--resolvers", nargs="+", default=["1.1.1.1", "9.9.9.9"])
    a = ap.parse_args()

    # Contrôle préalable : les résolveurs doivent répondre
    for server in a.resolvers:
        if query_rcode("example.com", server) != NOERROR:
            sys.exit(f"❌ Le résolveur {server} ne répond pas (UDP 53 bloqué ?). "
                     "Rien n'a été vérifié ni modifié.")
        if query_rcode("domaine-inexistant-check-urls.invalid", server) != NXDOMAIN:
            sys.exit(f"❌ Le résolveur {server} ne renvoie pas NXDOMAIN pour un domaine "
                     "inexistant : réponses DNS non fiables. Rien n'a été modifié.")

    if a.restore:
        return restore(domains.CATEGORIES[a.categorie or "jeux"], a.restore, a)

    cats = [domains.CATEGORIES[a.categorie]] if a.categorie else domains.CATEGORIES.values()
    for cat in cats:
        check_category(cat, a)


def check_category(cat, a):
    entries = domains.load_or_exit(cat)
    # Les adresses IP ne sont pas des noms DNS : elles paraîtraient toujours
    # inexistantes (NXDOMAIN). On ne les vérifie pas, elles sont conservées.
    hosts = sorted({host_of(e) for e in entries
                    if host_of(e) and not domains.IPV4_RE.match(host_of(e))})
    print(f"\n=== {cat.name} : {len(hosts)} domaines à vérifier via {', '.join(a.resolvers)}…")

    t0 = time.time()
    first = scan(hosts, a.resolvers, a.workers, "1er passage")
    suspects = [h for h, s in first.items() if s == "dead"]
    unknown = [h for h, s in first.items() if s == "unknown"]
    if suspects:
        time.sleep(5)
        second = scan(suspects, a.resolvers, a.workers, "contre-vérification")
        dead = sorted(h for h in suspects if second[h] == "dead")
    else:
        dead = []

    report = HERE / f"dead_domains_{cat.key}_{date.today().isoformat()}.txt"
    report.write_text("\n".join(dead) + ("\n" if dead else ""), encoding="utf-8")
    print(f"\n⏱  {time.time() - t0:.0f} s — {len(hosts) - len(dead) - len(unknown)} actifs, "
          f"{len(dead)} inexistants, {len(unknown)} sans réponse (conservés).")
    for h in dead:
        print(f"  ❌ {h}")
    print(f"📄 Liste enregistrée dans {report.name}")

    if not dead:
        return
    if len(dead) > 0.15 * len(hosts):
        print("\n⚠️  Plus de 15 % des domaines paraissent inexistants : résultat suspect "
              "(DNS intercepté ou filtré ?). Suppression bloquée par sécurité.")
        return
    if not a.apply:
        print("\nAucune modification. Relancez avec --apply pour supprimer ces domaines.")
        return
    if not a.yes:
        if input(f"\nSupprimer ces {len(dead)} domaines de {cat.name} ? [o/N] ").strip().lower() not in ("o", "oui", "y", "yes"):
            print("Annulé, rien n'a été modifié.")
            return
    n = remove_entries(cat, entries, set(dead))
    print(f"🗑  {n} entrées retirées de {domains.rel(cat.source)}, listes régénérées.")


if __name__ == "__main__":
    main()
