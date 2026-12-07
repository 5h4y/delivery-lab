import base64
import dns.resolver
from cryptography.hazmat.primitives.serialization import load_der_public_key


def get_dkim_record(selector, domain):
    query = f"{selector}._domainkey.{domain}"
    try:
        answers = dns.resolver.resolve(query, "TXT")
    except Exception as e:
        print(f"Lookup failed for {query}: {e}")
        return None
    # 255 byte DNS char-string limit, joins separate strings back together
    return "".join(b.decode() for b in answers[0].strings)


def parse_dkim_record(record):
    fields = {}
    for part in record.split(";"):
        if "=" in part:
            key, value = part.split("=", 1)
            fields[key.strip()] = value.strip()
    return fields


def get_key_size(p_val):
    """Strip whitespace + fix padding for key bit length, otherwise it gets a bit wonky. If you only measure len e.g. a 2048-bit key is returned as 2352 bits. Also bc it's a DER-encoded structure so it's essentially wrapped and needs to be decoded."""
    try:
        p_val = "".join(p_val.split())
        der = base64.b64decode(p_val + "=" * (-len(p_val) % 4))
        return load_der_public_key(der).key_size
    except Exception:
        return None


def main():
    selector = input("DKIM selector: ").strip()
    domain = input("Root domain: ").strip()

    record = get_dkim_record(selector, domain)
    if not record:
        print("No DKIM record found.")
        return

    print(f"\nDomain   : {domain}")
    print(f"Selector : {selector}")
    print(f"\nRaw record:\n{record}\n")

    fields = parse_dkim_record(record)
    for key, value in fields.items():
        print(f"{key}: {value}")

    p = fields.get("p")
    if p is None:
        print("\nNo 'p' tag found.")
    elif p == "":
        print("\nKey has been revoked (empty 'p').")
    else:
        size = get_key_size(p)
        print(f"\nKey size: {f'{size} bits' if size else 'unable to determine'}")


if __name__ == "__main__":
    main()