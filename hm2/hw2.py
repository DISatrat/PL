# === ВАРИАНТ ===
# ДЗ2 · вариант для: DISatrat
# Журнал трат из общего чата — как есть. Каждая трата делится поровну
# между её участниками. Компания («все») — все люди из ALIASES.
LOG = """
Миша: фрукты 431.00 р, на Сергея, Юлю, Ивана, Михаила
Миша заплатил 5900 за трансфер, на всех
миша: аптека 3256₽, на Мишу, Юлию, Серёжу
Сережа — 3 113 ₽, квест, все кроме Елены
Юля: дрова 2748.44 ₽, на Петра, Елену, Сережу, Юлию, Михаила и Ивана
Сергей: продукты 1797.05, на юлю, Мишу
Иван заплатил 2580 за прокат лодки, на всех
Сережа — 2 033.18 р, караоке, все кроме Серёжи
Сережа: продукты 1 797.05 ₽, на Юлю и Мишу
yulya: шашлык 2 847 руб, на Мишу, Елену, петю, Ивана
"""

# Как человека могут написать в журнале (ключ — в нижнем регистре)
# → кто это на самом деле.
ALIASES = {
    "елена": "Елена", "лена": "Елена", "елену": "Елена", "лену": "Елена",
    "елены": "Елена", "лены": "Елена", "lena": "Елена",
    "иван": "Иван", "ваня": "Иван", "ивана": "Иван", "ваню": "Иван",
    "вани": "Иван", "vanya": "Иван",
    "михаил": "Михаил", "миша": "Михаил", "михаила": "Михаил",
    "мишу": "Михаил", "миши": "Михаил", "misha": "Михаил",
    "пётр": "Пётр", "петр": "Пётр", "петя": "Пётр", "петра": "Пётр",
    "петю": "Пётр", "пети": "Пётр", "petya": "Пётр",
    "сергей": "Сергей", "серёжа": "Сергей", "сережа": "Сергей",
    "сергея": "Сергей", "серёжу": "Сергей", "сережу": "Сергей",
    "серёжи": "Сергей", "сережи": "Сергей", "seryozha": "Сергей",
    "юлия": "Юлия", "юля": "Юлия", "юлию": "Юлия", "юлю": "Юлия",
    "юлии": "Юлия", "юли": "Юлия", "yulya": "Юлия",
}
# === КОНЕЦ ВАРИАНТА ===
GROUPED_LIST = {}
each_balance_plus = {}
each_balance_minus = {}
GROUPED = {}
ALL_KEYWORDS = ['все','всех']
EXCEPTWORDS = ['кроме']
balance = {}

operations = LOG.split("\n")
operations = operations[1:len(operations)-1]

# Группировка имен
for alias, name in ALIASES.items():
    if name not in GROUPED_LIST:
        GROUPED_LIST[name] = []
    GROUPED_LIST[name].append(alias.lower())

for name, alias in GROUPED_LIST.items():
    GROUPED[tuple(alias)] = name

for name in GROUPED_LIST:
    each_balance_plus[name]=0
    each_balance_minus[name]=0

#Баланс каждого
for line in operations:
    operation = line.split(" ")
    pay_name = operation[0].strip(" \t:;-").lower() #  ИИ
    all_participants = []
    price = None

    merged = []
    i = 0
    while i < len(operation):
        word = operation[i]
        if word.isdigit() and i + 1 < len(operation) and operation[i + 1].isdigit():
            merged.append(word + operation[i + 1])
            i += 2
        else:
            merged.append(word)
            i += 1

    for word in merged:
    # оставляем только цифры и точку
        cleaned = ""
        for ch in word:
            if ch.isdigit() or ch == ".":
                cleaned += ch

        if cleaned == "":
            continue

        # проверяем, что там есть хоть одна цифра
        has_digit = False
        for ch in cleaned:
            if ch.isdigit():
                has_digit = True
                break
        if not has_digit:
            continue

        price = float(cleaned)
        break

    if price is None:
        continue

    payer = ''
    for aliases, name in GROUPED.items():
        if pay_name in aliases:
            payer = name
            break

    if payer == '':
        continue

    # Кто платил
    each_balance_plus[payer] += price

    # Кто должен
    participants = []
    excluded = []
    has_all = False
    except_mode = False

    for word in operation:
        w_clean = word.strip(" \t:;-.,").lower()

        if w_clean in ALL_KEYWORDS:
            has_all = True
            continue

        if w_clean in EXCEPTWORDS:
            except_mode = True
            continue

        if except_mode:
            for aliases, name in GROUPED.items():
                if w_clean in aliases:
                    if name not in excluded:
                        excluded.append(name)
                    break
        else:
            for aliases, name in GROUPED.items():
                if w_clean in aliases:
                    if name not in participants:
                        participants.append(name)
                    break

    if has_all:
        participants = []
        for name in GROUPED_LIST:
            if name not in excluded:
                participants.append(name)
    else:
        final = []
        for name in participants:
            if name not in excluded:
                final.append(name)
        participants = final

    if len(participants) == 0:
        continue

    total_kop = round(price * 100)
    n = len(participants)
    base = total_kop // n
    rem = total_kop % n
    # ИИ
    for idx in range(n):
        p = participants[idx]
        if idx < rem:
            share_kop = base + 1
        else:
            share_kop = base
        share_rub = share_kop / 100
        each_balance_minus[p] += share_rub

    all_participants.append(participants)

    all_participants.append(participants)

common = None
for p_list in all_participants:
    if common is None:
        common = set(p_list)
    else:
        common = common & set(p_list) #ИИ

if common is None:
    common = set()

# Список переводов
for name in GROUPED_LIST:
    balance[name] = each_balance_plus[name] - each_balance_minus[name]
debtors = [] #  долг положительным числом
creditors = [] #  положительным числом

for name in balance:
    b = balance[name]
    if b < -0.005:                 # должен 
        debtors.append([name, -b])
    elif b > 0.005:                # ему должны
        creditors.append([name, b])

transfers = []

i = 0   # должник
j = 0   # кредитор

while i < len(debtors) and j < len(creditors):
    debtor_name, debt = debtors[i]
    creditor_name, credit = creditors[j]

    # сколько переводим - минимум из долга и кредита
    amount = debt
    if credit < amount:
        amount = credit

    # записываем перевод
    transfers.append((debtor_name, creditor_name, amount))

    # уменьшаем долг и кредит
    debtors[i][1] = debt - amount
    creditors[j][1] = credit - amount

    # кто обнулился двигаем дальше
    if debtors[i][1] < 0.005:
        i += 1
    if creditors[j][1] < 0.005:
        j += 1

transfers.sort()

for t in transfers:
    debtor, creditor, amount = t
    print(f"{debtor} → {creditor}: {round(amount, 2)}")

            
print(f"Кто платил - {each_balance_plus} \n")
print(f"Сколько должен - {each_balance_minus}\n")
print(f"Участвовали во всех тратах - {common}")
            






