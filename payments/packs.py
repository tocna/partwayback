"""Credit packs. The server is the only source of truth for prices.

The app sends a pack id, never an amount. Prices are in naira (whole naira);
Paystack wants kobo, so we multiply by 100 when talking to it.

Pick prices so that price per credit is comfortably above what one fal.ai
generation costs you, plus Paystack's fee (about 1.5% + N100 on larger payments).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CreditPack:
    id: str
    credits: int
    price_naira: int
    label: str

    @property
    def amount_kobo(self) -> int:
        return self.price_naira * 100


CREDIT_PACKS: dict[str, CreditPack] = {
    p.id: p
    for p in [
        CreditPack("starter", 5, 1000, "Starter"),
        CreditPack("popular", 15, 2500, "Popular"),
        CreditPack("pro", 40, 5500, "Pro"),
    ]
}


def get_pack(pack_id: str) -> CreditPack | None:
    return CREDIT_PACKS.get(pack_id)
