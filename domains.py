#!/usr/bin/env python3
"""Gestion des listes de blocage, une par catégorie (jeux, messageries, réseaux sociaux).

Dans chaque dossier de catégorie, domaines.txt est la seule source. La liste
AdGuard et le profil Apple en sont générés : on ne les modifie jamais à la main.
Au-delà de 500 domaines, une catégorie peut être découpée en plusieurs profils
Apple (dossier apple/) : Apple recommande au plus 500 adresses par filtre.

Usage :
  ./domains.py build [catégorie ...]        # normalise les sources (tri, doublons),
                                            # puis génère listes AdGuard et profils Apple
  ./domains.py check [catégorie ...]        # vérifie que tout est à jour, ne modifie rien
                                            # (code de sortie 1 sinon : utilisable en CI)
  ./domains.py add <catégorie> [domaine ...]     # sans domaine : collez-les, puis Ctrl+D
  ./domains.py remove <catégorie> [domaine ...]  # sans domaine : saisie interactive

Catégories : jeux, messageries, reseaux-sociaux (toutes par défaut pour build/check).

Les domaines saisis sont normalisés : minuscules, sans « http(s):// », sans
« || » ni « ^ » AdGuard, sans « / » final. La comparaison est toujours EXACTE :
retirer « games.fr » ne touche jamais « 1001games.fr ».
Aucune dépendance : Python 3 seul (macOS ou Linux).
"""
import argparse
import re
import sys
import uuid
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
HOMEPAGE = "https://github.com/Mafraysse/School-Web-Filter"
RAW_BASE = "https://raw.githubusercontent.com/Mafraysse/School-Web-Filter/main"


@dataclass(frozen=True)
class Category:
    key: str
    name: str            # nom affiché
    description: str     # « … les <description> »
    identifier: str      # PayloadIdentifier du profil Apple (ne pas changer : sert
                         # à remplacer le profil déjà installé sur les appareils)
    legacy_adguard: str = ""   # ancien emplacement conservé pour les abonnements
    split_apple: bool = False  # profils Apple découpés par tranches de MAX_URLS

    @property
    def folder(self):
        return HERE / self.key

    @property
    def source(self):
        return self.folder / "domaines.txt"

    @property
    def adguard(self):
        return self.folder / f"{self.key}-adguard.txt"

    @property
    def mobileconfig(self):
        return self.folder / f"{self.key}-apple.mobileconfig"

    @property
    def apple_folder(self):
        return self.folder / "apple"

    def mobileconfig_part(self, i):
        return self.apple_folder / f"{self.key}-apple-{i:02d}.mobileconfig"


CATEGORIES = {c.key: c for c in (
    Category("jeux", "Jeux",
             "sites de jeux en ligne, de jeux web et les plateformes de jeux",
             "com.gamestreamingsocial.webcontentfilter",
             legacy_adguard="AdGuard_games_streaming_social_list.txt",
             split_apple=True),
    Category("messageries", "Messageries",
             "messageries instantanées (WhatsApp, Telegram, Signal, Viber…)",
             "com.gamestreamingsocial.messaging"),
    Category("reseaux-sociaux", "Réseaux sociaux",
             "réseaux sociaux (TikTok, Instagram, Facebook, X, Discord…)",
             "com.gamestreamingsocial.socialnetworks",
             split_apple=True),
)}

# Apple : « Limit the number of these URLs to no more than 500 » (DenyListURLs).
MAX_URLS = 500

VERSION_RE = re.compile(r"^! Version: (.+)$", re.M)

LABEL = r"[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?"
HOST_RE = re.compile(rf"^(?:{LABEL}\.)+(?:[a-z]{{2,63}}|xn--[a-z0-9-]{{1,59}})$")
IPV4_RE = re.compile(r"^(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)$")
PATH_RE = re.compile(r"^(?:/[a-z0-9._~%!$'()*+,;=:@-]+)+$")


# --------------------------------------------------------------------------- #
# Normalisation et validation
# --------------------------------------------------------------------------- #
def normalize(text):
    """Renvoie (entrée normalisée, None) ou (None, raison du refus)."""
    e = text.strip().lower()
    if not e:
        return None, "vide"
    if e.startswith("||"):
        e = e[2:]
    e = e.rstrip("^")
    e = re.sub(r"^[a-z][a-z0-9+.-]*://", "", e)
    e = e.rstrip("/")
    if not e:
        return None, "vide"
    if any(c.isspace() for c in e):
        return None, "contient un espace"
    if any(c in e for c in "?#&\"<>"):
        return None, "contient ? # & \" < ou > (seuls un domaine et un chemin simple sont acceptés)"

    host, slash, path = e.partition("/")
    host = host.rstrip(".")
    if ":" in host:
        return None, "ne doit pas contenir de port"
    try:
        host = host.encode("idna").decode("ascii")       # domaines accentués -> punycode
    except UnicodeError:
        return None, "nom de domaine invalide"
    if not (HOST_RE.match(host) or IPV4_RE.match(host)) or len(host) > 253:
        return None, "nom de domaine invalide"
    if slash:
        path = "/" + path
        if not PATH_RE.match(path):
            return None, "chemin invalide"
        return host + path, None
    return host, None


def read_source(cat):
    """Lit domaines.txt d'une catégorie. Renvoie (entrées valides, erreurs)."""
    entries, errors = [], []
    if not cat.source.exists():
        return entries, [f"  {rel(cat.source)} introuvable"]
    for n, line in enumerate(cat.source.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        entry, err = normalize(line)
        if err:
            errors.append(f"  {rel(cat.source)}, ligne {n} : {line.strip()!r} : {err}")
        else:
            entries.append(entry)
    return entries, errors


def load_or_exit(cat):
    entries, errors = read_source(cat)
    if errors:
        print(f"❌ {rel(cat.source)} contient des entrées invalides, rien n'a été modifié :",
              file=sys.stderr)
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    return entries


def rel(path):
    return str(path.relative_to(HERE))


# --------------------------------------------------------------------------- #
# Génération
# --------------------------------------------------------------------------- #
def render_adguard(cat, entries, path):
    rules = "".join(f"||{e}^\n" for e in entries)
    version = date.today().strftime("%Y.%m.%d")
    if path.exists():                       # contenu inchangé -> on garde la version
        current = path.read_text(encoding="utf-8")
        m = VERSION_RE.search(current)
        if m and current.endswith("\n\n" + rules):
            version = m.group(1)
    header = [
        "[Adblock Plus]",
        f"! Title: School Web Filter – {cat.name}",
        f"! Description: Liste de blocage communautaire pour les {cat.description}.",
        f"! Version: {version}",
        f"! Homepage: {HOMEPAGE}",
        f"! Fichier généré par domains.py depuis {rel(cat.source)} : ne pas modifier à la main.",
    ]
    if path != cat.adguard:
        header.append(f"! Copie conservée pour les abonnements existants. Nouvelle adresse : "
                      f"{RAW_BASE}/{rel(cat.adguard)}")
    return "\n".join(header) + "\n\n" + rules


def render_mobileconfig(cat, entries, part=None, total=None):
    """Profil Apple d'une catégorie, ou de la tranche part/total d'une catégorie
    découpée. La tranche 1 garde l'identifiant de l'ancien profil unique : en
    l'installant, iOS remplace ce profil au lieu de l'ajouter."""
    identifier = cat.identifier if not part or part == 1 else f"{cat.identifier}.{part:02d}"
    # UUID déterministes : le fichier ne change que si la liste change.
    filter_id = identifier + ".filter"
    profile_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, identifier)).upper()
    payload_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, filter_id)).upper()
    content_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, filter_id + ".content")).upper()
    name = escape(cat.name + (f" ({part}/{total})" if part else ""))
    description = f"Bloque {len(entries)} domaines : {cat.description}."
    if part:
        description += (f" Partie {part} sur {total} (de {entries[0]} à {entries[-1]}) :"
                        f" installez les {total} profils pour bloquer toute la liste.")
    # Une seule adresse par domaine, en https:// : Apple recommande au plus
    # MAX_URLS adresses dans DenyListURLs.
    urls = "".join(f"\t\t\t\t<string>https://{escape(e)}</string>\n" for e in entries)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>PayloadDisplayName</key>
	<string>Filtre web – {name}</string>
	<key>PayloadDescription</key>
	<string>{escape(description)}</string>
	<key>PayloadIdentifier</key>
	<string>{identifier}</string>
	<key>PayloadType</key>
	<string>Configuration</string>
	<key>PayloadUUID</key>
	<string>{profile_uuid}</string>
	<key>PayloadVersion</key>
	<integer>1</integer>
	<key>PayloadContent</key>
	<array>
		<dict>
			<key>PayloadType</key>
			<string>com.apple.webcontent-filter</string>
			<key>PayloadIdentifier</key>
			<string>{filter_id}</string>
			<key>PayloadUUID</key>
			<string>{payload_uuid}</string>
			<key>PayloadVersion</key>
			<integer>1</integer>
			<key>PayloadDisplayName</key>
			<string>Filtre web – {name}</string>
			<key>ContentFilterUUID</key>
			<string>{content_uuid}</string>
			<key>FilterType</key>
			<string>BuiltIn</string>
			<key>AutoFilterEnabled</key>
			<false/>
			<key>DenyListURLs</key>
			<array>
{urls}			</array>
		</dict>
	</array>
</dict>
</plist>
"""


def outputs(cat, entries):
    """Renvoie (entrées triées, {fichier: contenu}, fichiers générés obsolètes)."""
    entries = sorted(set(entries))
    files = {
        cat.source: "".join(e + "\n" for e in entries),
        cat.adguard: render_adguard(cat, entries, cat.adguard),
    }
    if cat.split_apple:
        parts = [entries[i:i + MAX_URLS] for i in range(0, len(entries), MAX_URLS)]
        for i, part in enumerate(parts, 1):
            files[cat.mobileconfig_part(i)] = render_mobileconfig(cat, part, i, len(parts))
    else:
        files[cat.mobileconfig] = render_mobileconfig(cat, entries)
    if cat.legacy_adguard:
        legacy = HERE / cat.legacy_adguard
        files[legacy] = render_adguard(cat, entries, legacy)
    # Profils d'un ancien découpage (liste raccourcie) ou d'avant le découpage.
    generated = set(cat.apple_folder.glob(f"{cat.key}-apple-*.mobileconfig"))
    generated.add(cat.mobileconfig)
    obsolete = sorted(p for p in generated if p.exists() and p not in files)
    return entries, files, obsolete


def write_if_changed(path, content):
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def build(cat, entries=None, quiet=False):
    """Écrit la source normalisée et les fichiers générés d'une catégorie."""
    if entries is None:
        entries = load_or_exit(cat)
    entries, files, obsolete = outputs(cat, entries)
    for path, content in files.items():
        path.parent.mkdir(exist_ok=True)
        changed = write_if_changed(path, content)
        if not quiet:
            print(f"{'✅ mis à jour' if changed else '·  inchangé  '} : {rel(path)}")
    for path in obsolete:
        path.unlink()
        if not quiet:
            print(f"🗑  supprimé   : {rel(path)}")
    if not quiet:
        n_paths = sum("/" in e for e in entries)
        print(f"   {cat.name} : {len(entries)} entrées"
              + (f" (dont {n_paths} avec un chemin)" if n_paths else "") + ".")
    return entries


# --------------------------------------------------------------------------- #
# Commandes
# --------------------------------------------------------------------------- #
def selected(args):
    unknown = [k for k in args.categories if k not in CATEGORIES]
    if unknown:
        sys.exit(f"❌ Catégorie inconnue : {', '.join(unknown)} "
                 f"(choix : {', '.join(CATEGORIES)})")
    return [CATEGORIES[k] for k in (args.categories or CATEGORIES)]


def cmd_build(args):
    for cat in selected(args):
        build(cat)


def cmd_check(args):
    ok = True
    for cat in selected(args):
        entries, errors = read_source(cat)
        if errors:
            print(f"❌ {cat.name} : entrées invalides\n" + "\n".join(errors))
            ok = False
            continue
        _, files, obsolete = outputs(cat, entries)
        stale = [rel(p) for p, c in files.items()
                 if not p.exists() or p.read_text(encoding="utf-8") != c]
        stale += [f"{rel(p)} (à supprimer)" for p in obsolete]
        if stale:
            print(f"❌ {cat.name} : pas à jour : " + ", ".join(stale))
            ok = False
        else:
            print(f"✅ {cat.name} : à jour ({len(set(entries))} entrées).")
    if not ok:
        print("   Corrigez les erreurs éventuelles, puis lancez ./domains.py build")
        sys.exit(1)


def read_inputs(args, prompt):
    if args:
        return args
    if sys.stdin.isatty():
        print(prompt)
    return [w for line in sys.stdin.read().splitlines() for w in line.split()]


def cmd_add(args):
    cat = CATEGORIES[args.category]
    entries = load_or_exit(cat)
    present, added = set(entries), []
    for text in read_inputs(args.domains, f"[{cat.name}] Collez les domaines (un par ligne), "
                                          "puis appuyez sur Entrée puis Ctrl+D :"):
        entry, err = normalize(text)
        if err:
            print(f"❌ Invalide : {text} ({err})")
        elif entry in present:
            print(f"⚠️  Déjà présent : {entry}")
        else:
            present.add(entry)
            added.append(entry)
            print(f"✅ Ajouté : {entry}")
    print(f"\n{len(added)} entrée(s) ajoutée(s) à {cat.name}.")
    if added:
        build(cat, entries + added)


def cmd_remove(args):
    cat = CATEGORIES[args.category]
    entries = load_or_exit(cat)
    present, removed = set(entries), set()
    for text in read_inputs(args.domains, f"[{cat.name}] Entrez le(s) domaine(s) à supprimer, "
                                          "puis Entrée et Ctrl+D :"):
        entry, err = normalize(text)
        if err:
            print(f"❌ Invalide : {text} ({err})")
        elif entry in present:
            present.discard(entry)
            removed.add(entry)
            print(f"🗑  Supprimé : {entry}")
        elif entry not in removed:
            print(f"⚠️  Non trouvé : {entry}")
            related = sorted(e for e in present
                             if e.endswith("." + entry) or e.startswith(entry + "/"))
            if related:
                print("   Entrées proches (non supprimées) : " + ", ".join(related[:10])
                      + (" …" if len(related) > 10 else ""))
    print(f"\n{len(removed)} entrée(s) supprimée(s) de {cat.name}.")
    if removed:
        build(cat, [e for e in entries if e not in removed])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    for name, func, help_ in (("build", cmd_build, "normaliser les sources et générer les listes"),
                              ("check", cmd_check, "vérifier que tout est à jour")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("categories", nargs="*", metavar="catégorie",
                       help=", ".join(CATEGORIES) + " (toutes par défaut)")
        p.set_defaults(func=func)
    for name, func, help_ in (("add", cmd_add, "ajouter des domaines"),
                              ("remove", cmd_remove, "supprimer des domaines")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("category", choices=list(CATEGORIES), metavar="catégorie",
                       help=", ".join(CATEGORIES))
        p.add_argument("domains", nargs="*", metavar="domaine")
        p.set_defaults(func=func)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
