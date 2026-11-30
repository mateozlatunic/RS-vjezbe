import asyncio
import time
import aiohttp
import math




# Zadatak 1: Simulacija slanja i obrade zahtjeva

async def posalji_zahtjev(kamera_id, trajanje):
    print(f"Kamera {kamera_id}: zahtjev poslan")
    await asyncio.sleep(trajanje)  # simulacija čekanja na odgovor
    print(f"Kamera {kamera_id}: odgovor primljen")
    return kamera_id


async def main():
    # 1) Sekvencijalno
    print("Sekvencijalno")
    start = time.perf_counter()

    rezultati = [
        await posalji_zahtjev(1, 3),
        await posalji_zahtjev(2, 1),
        await posalji_zahtjev(3, 2),
    ]

    kraj = time.perf_counter()
    print(f"Rezultati: {rezultati}")
    print(f"Trajanje: {kraj - start:.2f} s")

    # 2) Konkurentno
    print("\nKonkurentno")
    start = time.perf_counter()

    rezultati = await asyncio.gather(
        posalji_zahtjev(1, 3),
        posalji_zahtjev(2, 1),
        posalji_zahtjev(3, 2),
    )

    kraj = time.perf_counter()
    print(f"Rezultati: {rezultati}")
    print(f"Trajanje: {kraj - start:.2f} s")


asyncio.run(main())

"""
Sekvencijalno: oko 6s, jer se čekanja zbrajaju (3 + 1 + 2).
Konkurentno: oko 3s, jer se čekanja preklapaju, pa je ukupno trajanje određeno najsporijom kamerom
"""




# Zadatak 2: Konkurentni dohvat činjenica o mačkama

async def dohvati_cinjenicu(klijent, broj_zahtjeva):
    async with klijent.get("https://catfact.ninja/fact") as odgovor:
        odgovor.raise_for_status()  
        podaci = await odgovor.json()

    print(f"Primljen odgovor na zahtjev {broj_zahtjeva}")
    return broj_zahtjeva, podaci["fact"], podaci["length"]


async def main():
    # jedna sesija za svih pet zahtjeva
    async with aiohttp.ClientSession() as klijent:
        korutine = [dohvati_cinjenicu(klijent, broj) for broj in range(1, 6)]
        rezultati = await asyncio.gather(*korutine)

    # broj_zahtjeva, cinjenica, duljina
    broj, cinjenica, duljina = max(rezultati, key=lambda r: r[2]) # vraca najveci element liste

    print("\nNajdulja činjenica:")
    print(cinjenica)
    print(f"Duljina: {duljina}")
    print(f"Broj zahtjeva: {broj}")


asyncio.run(main())




# Zadatak 3: Istek vremena i obrada iznimki

async def dohvati_brzinu(kamera_id):
    # trajanje u sekundama, brzina u km/h
    kamere = {
        1: (0.2, 48),
        2: (2, 65),
        3: (0.1, None),  # kamera javlja grešku
        4: (0.4, 52),
    }
    trajanje, brzina = kamere[kamera_id]
    await asyncio.sleep(trajanje)

    if kamera_id == 3:
        raise ConnectionError("Veza s kamerom nije uspjela")

    return brzina


async def obradi_ocitanje(kamera_id):
    # kamera_id, brzina, razlog_neuspjeha
    try:
        brzina = await asyncio.wait_for(dohvati_brzinu(kamera_id), timeout=1)
        return kamera_id, brzina, None
    except asyncio.TimeoutError:
        return kamera_id, None, "isteklo vrijeme čekanja"
    except ConnectionError as e:
        return kamera_id, None, f"greška u vezi: {e}"


async def main():
    rezultati = await asyncio.gather(*[obradi_ocitanje(i) for i in range(1, 5)])

    brzine = []
    for kamera_id, brzina, razlog in rezultati:
        if razlog is None:
            print(f"Kamera {kamera_id}: {brzina} km/h")
            brzine.append(brzina)
        else:
            print(f"Kamera {kamera_id}: {razlog}")

    if brzine:
        prosjek = sum(brzine) / len(brzine)
        print(f"\nProsječna brzina: {prosjek:.1f} km/h")
    else:
        print("\nNema uspješnih očitanja, prosjek se ne može izračunati.")


asyncio.run(main())

"""
Svaka kamera dobiva isteklo vrijeme čekanja, a na kraju će se ispisati:
Nema uspješnih očitanja, prosjek se ne može izračunati.

Provjera if brzine:
Bez nje bi sum(brzine) / len(brzine) dijelio s nulom i program bi pao uz ZeroDivisionError.
"""




# Zadatak 4: Ograničavanje broja aktivnih zahtjeva

aktivni = 0     # koliko je zahtjeva trenutno u obradi
najvise = 0     # najveća vrijednost


async def obradi_zahtjev(broj_zahtjeva, semafor):
    global aktivni, najvise  # promijenjena varijabla izvan funkcije

    async with semafor:
        aktivni += 1
        najvise = max(najvise, aktivni)
        print(f"Zahtjev {broj_zahtjeva}: početak (aktivnih: {aktivni})")

        try:
            await asyncio.sleep(1)  # simulacija obrade
        finally:
            aktivni -= 1  # smanjuje se i ako dođe do greške

        print(f"Zahtjev {broj_zahtjeva}: kraj")


async def main():
    global aktivni, najvise

    for ogranicenje in (3, 4):
        aktivni = 0
        najvise = 0
        semafor = asyncio.Semaphore(ogranicenje)  

        print(f"\n--- Ograničenje: {ogranicenje} ---")
        start = time.perf_counter()

        await asyncio.gather(*[obradi_zahtjev(i, semafor) for i in range(1, 9)])

        trajanje = time.perf_counter() - start
        procjena = math.ceil(8 / ogranicenje) * 1  # Zaokružuje broj naviše: math.ceil(8 / 3) je math.ceil(2.67), odnosno 3

        print(f"Najveći broj aktivnih zahtjeva: {najvise}")
        print(f"Ukupno trajanje: {trajanje:.2f} s (procjena: {procjena} s)")


asyncio.run(main())

"""
Kad sve obrade traju jednako:
trajanje = ⌈broj zahtjeva / ograničenje⌉ * trajanje jedne obrade

Zaokružuje se naviše jer i nepotpuna zadnja grupa traje punu sekundu.
"""




# Zadatak 5: Ponovni pokušaji nakon isteka vremena

# trajanje dohvata za svaki pokušaj (sec) 
trajanja = {1: 0.8, 2: 0.6, 3: 0.1}


async def dohvati_brzinu(pokusaj):
    await asyncio.sleep(trajanja[pokusaj])
    return 54


async def dohvati_s_ponavljanjem():
    max_pokusaja = 3
    odgoda = 0.5

    for pokusaj in range(1, max_pokusaja + 1):
        print(f"Pokušaj {pokusaj}/{max_pokusaja}")
        try:
            brzina = await asyncio.wait_for(dohvati_brzinu(pokusaj), timeout=0.3)
            print(f"Pokušaj {pokusaj}: uspjeh")
            return brzina
        except asyncio.TimeoutError:
            print(f"Pokušaj {pokusaj}: isteklo vrijeme")

            if pokusaj < max_pokusaja:  # nakon zadnjeg pokušaja se ne čeka
                print(f"Čekam {odgoda} s prije sljedećeg pokušaja")
                await asyncio.sleep(odgoda)
                odgoda *= 2

    return None  # svi pokušaji su istekli


async def main():
    for opis, trece_trajanje in (("Slučaj 1", 0.1), ("Slučaj 2", 0.8)):
        print(f"\n--- {opis} ---")
        trajanja[3] = trece_trajanje

        brzina = await dohvati_s_ponavljanjem()

        if brzina is None:
            print("Neuspjeh: kamera nije odgovorila na vrijeme.")
        else:
            print(f"Brzina: {brzina} km/h")


asyncio.run(main())

"""
Klijent je poslao 3 zahtjeva, a između pokušaja čekao 2 puta
"""



# Zadatak 6: Pouzdan dohvat činjenica o mačkama

async def dohvati_cinjenicu(klijent, broj_zahtjeva):
    async with klijent.get("https://catfact.ninja/fact") as odgovor:
        odgovor.raise_for_status()
        podaci = await odgovor.json()
        return podaci["fact"]


pozivi = {}  # broji pozive po zahtjevu (samo za simulaciju)


async def simulirani_dohvat(klijent, broj_zahtjeva):
    pozivi[broj_zahtjeva] = pozivi.get(broj_zahtjeva, 0) + 1

    if broj_zahtjeva == 2 and pozivi[broj_zahtjeva] == 1:
        await asyncio.sleep(3)  # zakasni samo u prvom pokušaju
    else:
        await asyncio.sleep(0.1)

    if broj_zahtjeva == 5:  # svaki put vraća 503
        raise aiohttp.ClientResponseError(request_info=None, history=(), status=503)

    return f"Simulirana činjenica {broj_zahtjeva}"


dohvat = simulirani_dohvat


async def dohvati_s_ponavljanjem(klijent, broj_zahtjeva, semafor):
    # vraća (broj_zahtjeva, broj_pokusaja, cinjenica, razlog_neuspjeha)
    max_pokusaja = 3
    odgoda = 0.5

    for pokusaj in range(1, max_pokusaja + 1):
        try:
            async with semafor:  # svaki pokušaj mora dobiti mjesto
                # 2s se mjeri tek od dobivanja mjesta
                cinjenica = await asyncio.wait_for(
                    dohvat(klijent, broj_zahtjeva), timeout=2
                )
            return broj_zahtjeva, pokusaj, cinjenica, None
        except asyncio.TimeoutError:
            razlog = "isteklo vrijeme čekanja"
        except aiohttp.ClientResponseError as e:
            razlog = f"HTTP status {e.status}"
            if e.status != 503:  # ostale statuse ne ponavljamo
                return broj_zahtjeva, pokusaj, None, razlog
        except aiohttp.ClientError as e:
            return broj_zahtjeva, pokusaj, None, f"mrežna greška: {e}"

        # izvan "async with", pa je mjesto već oslobođeno
        if pokusaj < max_pokusaja:
            await asyncio.sleep(odgoda)
            odgoda *= 2

    return broj_zahtjeva, max_pokusaja, None, razlog


async def main():
    semafor = asyncio.Semaphore(3)

    async with aiohttp.ClientSession() as klijent:
        rezultati = await asyncio.gather(
            *[dohvati_s_ponavljanjem(klijent, i, semafor) for i in range(1, 9)]
        )

    uspjesni = neuspjesni = ukupno = 0

    for broj, pokusaji, cinjenica, razlog in rezultati:
        ukupno += pokusaji
        if razlog is None:
            uspjesni += 1
            print(f"Zahtjev {broj} (pokušaja: {pokusaji}): {cinjenica}")
        else:
            neuspjesni += 1
            print(f"Zahtjev {broj} (pokušaja: {pokusaji}): NEUSPJEH, {razlog}")

    print(f"\nDohvaćeno činjenica: {uspjesni}")
    print(f"Neuspješnih zahtjeva: {neuspjesni}")
    print(f"Ukupno pokušaja: {ukupno}")


asyncio.run(main())