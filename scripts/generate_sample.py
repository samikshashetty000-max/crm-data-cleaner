"""Generate a synthetic, deliberately messy CRM contacts export.

All names, companies, emails (example.com/.org/.net, reserved for docs by
RFC 2606) and phone numbers (555-01xx in the US, Ofcom drama range in the
UK) are fictional. Run: python scripts/generate_sample.py > sample_data/contacts_raw.csv
"""

import csv
import random
import sys

random.seed(42)

FIRST = [
    "Ava",
    "Liam",
    "Priya",
    "Noah",
    "Mei",
    "Omar",
    "Sofia",
    "Arjun",
    "Chloe",
    "Mateo",
    "Zara",
    "Ethan",
    "Ananya",
    "Lucas",
    "Fatima",
    "Oliver",
    "Isla",
    "Rohan",
    "Grace",
    "Kenji",
]
LAST = [
    "Patel",
    "Smith",
    "O'Brien",
    "Garcia",
    "Chen",
    "Khan",
    "McKay",
    "Rossi",
    "Nair",
    "Dubois",
    "van der Berg",
    "Okafor",
    "Silva",
    "Kowalski",
    "Hughes",
    "Iyer",
    "Tanaka",
    "Murphy",
    "Lopez",
    "Fischer",
]
COMPANIES = [
    "Northwind Traders",
    "Contoso Ltd",
    "Fabrikam Inc",
    "Adventure Works",
    "Tailspin Toys",
    "Wide World Importers",
    "Litware Inc",
    "Proseware",
]
DOMAINS = ["example.com", "example.org", "example.net"]
COUNTRIES = [
    ("US", ["USA", "United States", "us", "U.S."]),
    ("GB", ["UK", "United Kingdom", "England"]),
    ("IN", ["India", "IN", "india"]),
]


def phone_for(country: str, i: int) -> str:
    if country == "US":
        n = f"555{100 + i % 100:04d}"[-7:]
        return random.choice(
            [
                f"({200 + i % 700}) {n[:3]}-{n[3:]}",
                f"{200 + i % 700}.{n[:3]}.{n[3:]}",
                f"+1 {200 + i % 700} {n[:3]} {n[3:]} x{i}",
            ]
        )
    if country == "GB":
        return random.choice(
            [f"07700 900{i % 1000:03d}", f"+44 7700 900{i % 1000:03d}", f"0044 7700 900{i % 1000:03d}"]
        )
    return random.choice([f"+91 98765 4{i % 10000:04d}", f"098765 4{i % 10000:04d}"])


def messy_case(s: str) -> str:
    return random.choice([s, s, s.upper(), s.lower(), f"  {s} "])


def main() -> None:
    rows = []
    for i in range(60):
        first, last = random.choice(FIRST), random.choice(LAST)
        code, spellings = random.choice(COUNTRIES)
        email = f"{first.lower()}.{last.lower().replace(' ', '').replace(chr(39), '')}{i}@{random.choice(DOMAINS)}"
        rows.append(
            {
                "First Name": messy_case(first),
                "Last Name": messy_case(last),
                "E-mail": random.choice([email, email.upper(), f" {email} "]),
                "Mobile": phone_for(code, i),
                "Company Name": random.choice(COMPANIES),
                "Country": random.choice(spellings),
                "Modified On": f"2026-{random.randint(1, 11):02d}-{random.randint(1, 28):02d}",
            }
        )

    # Duplicates: same email with different casing / later update / missing phone.
    for src in random.sample(rows[:60], 8):
        dup = dict(src)
        dup["E-mail"] = src["E-mail"].strip().upper()
        dup["Mobile"] = random.choice(["", src["Mobile"]])
        dup["Modified On"] = "2026-12-01"
        rows.append(dup)

    # Broken rows the validator should reject or flag.
    rows += [
        {
            "First Name": "",
            "Last Name": "Nobody",
            "E-mail": "no.first@example.com",
            "Mobile": "",
            "Company Name": "Litware Inc",
            "Country": "USA",
            "Modified On": "2026-05-05",
        },
        {
            "First Name": "Bad",
            "Last Name": "Email",
            "E-mail": "bad.email@@example",
            "Mobile": "",
            "Company Name": "Proseware",
            "Country": "UK",
            "Modified On": "2026-06-06",
        },
        {
            "First Name": "No",
            "Last Name": "Contact",
            "E-mail": "",
            "Mobile": "",
            "Company Name": "Contoso Ltd",
            "Country": "India",
            "Modified On": "2026-07-07",
        },
        {
            "First Name": "Short",
            "Last Name": "Phone",
            "E-mail": "",
            "Mobile": "12345",
            "Company Name": "Fabrikam Inc",
            "Country": "USA",
            "Modified On": "2026-08-08",
        },
        {
            "First Name": "Typo",
            "Last Name": "Domain",
            "E-mail": "typo.domain@gmial.com",
            "Mobile": "",
            "Company Name": "Tailspin Toys",
            "Country": "US",
            "Modified On": "2026-09-09",
        },
    ]
    random.shuffle(rows)

    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0].keys()), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
