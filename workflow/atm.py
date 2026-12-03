"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        Raise CannotDispenseError if the chain cannot make the amount.
        Tries the most notes first; if the rest of the chain fails, tries fewer.
        """
        for taken in range(min(self.count, amount // self.denomination), -1, -1):
            rest = amount - taken * self.denomination
            if self.next is None:
                if rest != 0:
                    continue
                sub: dict[int, int] = {}
            else:
                try:
                    sub = self.next.plan(rest)
                except CannotDispenseError:
                    continue
            return ({self.denomination: taken} if taken else {}) | sub
        raise CannotDispenseError(f"cannot dispense {amount}")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays = [Tray(d, c) for d, c in sorted(cash.items(), reverse=True)]
        for a, b in zip(self._trays, self._trays[1:]):
            a.set_next(b)

    @property
    def balance(self) -> int:
        return sum(t.denomination * t.count for t in self._trays)

    def notes(self) -> dict[int, int]:
        return {t.denomination: t.count for t in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance:
            raise InsufficientFundsError(f"requested {amount}, balance {self.balance}")
        if not self._trays:
            raise CannotDispenseError(f"cannot dispense {amount}")
        result = self._trays[0].plan(amount)
        for t in self._trays:
            t.count -= result.get(t.denomination, 0)
        return result
