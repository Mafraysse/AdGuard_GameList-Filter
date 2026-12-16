#!/usr/bin/env python3
"""Vérifie les domaines de Domain_list_raw.txt et repère ceux qui n'existent plus.

Un domaine n'est considéré comme mort que s'il est INEXISTANT dans le DNS
(réponse NXDOMAIN) sur deux résolveurs publics indépendants, et ce à deux
passages successifs. Un site qui bloque les robots, répond lentement ou
renvoie une erreur HTTP est donc conservé : il existe toujours.

Les résolveurs publics sont interrogés directement (UDP 53), pour que le test
ne soit pas faussé par un filtrage local (AdGuard Home, pare-feu DNS…), qui
ferait passer les domaines bloqués pour morts.

Usage :
  ./check_urls.py            # vérifie et affiche la liste, ne modifie rien
  ./check_urls.py --apply    # vérifie, demande confirmation, supprime,
                             # puis régénère le .mobileconfig
  ./check_urls.py --restore restore_candidates.txt [--apply]
                             # re-teste des domaines retirés et réintègre ceux
                             # qui existent encore
Options : --workers N (défaut 50), --resolvers 1.1.1.1 9.9.9.9
Aucune dépendance : Python 3 seul (macOS ou Linux).
"""
import argparse, random, re, socket, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "Domain_list_raw.txt"
ADGUARD = HERE / "AdGuard_games_streaming_social_list.txt"
GENERATOR = HERE / "generate_mobileconfig.sh"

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


def remove_entries(dead_hosts):
    """Retire, par correspondance EXACTE, les lignes concernées des deux listes."""
    raw_lines = RAW.read_text(encoding="utf-8").splitlines()
    kept_raw = [l for l in raw_lines if not (l.strip() and host_of(l) in dead_hosts)]
    RAW.write_text("\n".join(kept_raw) + "\n", encoding="utf-8")

    rule = re.compile(r"^\|\|([^/^$]+)\^")
    ag_lines = ADGUARD.read_text(encoding="utf-8").splitlines()
    kept_ag = []
    for l in ag_lines:
        m = rule.match(l.strip())
        if m and m.group(1).lower() in dead_hosts:
            continue
        kept_ag.append(l)
    ADGUARD.write_text("\n".join(kept_ag) + "\n", encoding="utf-8")
    return len(raw_lines) - len(kept_raw), len(ag_lines) - len(kept_ag)


def restore(candidates_file, a):
    """Re-teste des domaines retirés et remet dans les listes ceux qui existent."""
    present = {host_of(l) for l in RAW.read_text(encoding="utf-8").splitlines() if l.strip()}
    entries, seen = [], set()
    for l in Path(candidates_file).read_text(encoding="utf-8").splitlines():
        if l.startswith("#"):
            continue
        e = l.split("\t")[0].strip().lower()
        h = host_of(e)
        if e and h and "." in h and h not in present and e not in seen:
            seen.add(e); entries.append(e)
    hosts = sorted({host_of(e) for e in entries})
    print(f"🔎 {len(hosts)} domaines candidats à la réintégration…")
    res = scan(hosts, a.resolvers, a.workers, "test")
    alive = [e for e in entries if res[host_of(e)] == "alive"]
    n_dead = sum(1 for h in hosts if res[h] == "dead")
    n_unk = sum(1 for h in hosts if res[h] == "unknown")
    report = HERE / f"restored_domains_{date.today().isoformat()}.txt"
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
    with RAW.open("a", encoding="utf-8") as f:
        f.write("\n".join(alive) + "\n")
    with ADGUARD.open("a", encoding="utf-8") as f:
        f.write("\n".join(f"||{e}^" for e in alive if "/" not in e) + "\n")
    print(f"➕ {len(alive)} domaines réintégrés dans {RAW.name} et {ADGUARD.name}.")
    if GENERATOR.exists():
        subprocess.run(["bash", str(GENERATOR)], check=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true",
                    help="appliquer les changements (après confirmation)")
    ap.add_argument("--restore", metavar="FICHIER",
                    help="re-tester des domaines retirés et réintégrer ceux qui existent")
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
        return restore(a.restore, a)

    entries = [l.strip() for l in RAW.read_text(encoding="utf-8").splitlines() if l.strip()]
    hosts = sorted({host_of(e) for e in entries if host_of(e)})
    print(f"🔎 {len(hosts)} domaines à vérifier via {', '.join(a.resolvers)}…")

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

    report = HERE / f"dead_domains_{date.today().isoformat()}.txt"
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
        if input(f"\nSupprimer ces {len(dead)} domaines des deux listes ? [o/N] ").strip().lower() not in ("o", "oui", "y", "yes"):
            print("Annulé, rien n'a été modifié.")
            return
    n_raw, n_ag = remove_entries(set(dead))
    print(f"🗑  {n_raw} lignes retirées de {RAW.name}, {n_ag} de {ADGUARD.name}.")
    if GENERATOR.exists():
        subprocess.run(["bash", str(GENERATOR)], check=False)


if __name__ == "__main__":
    main()
