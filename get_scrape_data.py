import re

from bs4 import BeautifulSoup # type: ignore 
# for some reason i have to ignore the import error for bs4 /shrug 
from shared import articles, headers, random, requests, debug_mode, damaged_articles, use_csv_instead
from point_calculator import calculate_points
from html_item_pointers import price_pointer, title_pointer, extra_data_pointer

def getscrapingdata(pages, include_damaged_vehicles, link_to_look):
    from debug_print import debug_print
    
    if debug_mode and False: # Change to False if you still want to look through all pages
        pages = 2
        
    debug_print(f"[DEBUG] Received link as {link_to_look}")
    for page in range(1, pages + 1):
        print(f"Scraping page {page}...")
        if page == 1:
            header = headers[random.randint(0, len(headers) - 1)]
            first_page = requests.get(link_to_look, headers={"User-Agent": header})
            soup = BeautifulSoup(first_page.text, "html.parser")
        else:
            header = headers[random.randint(0, len(headers) - 1)]
            next_page = requests.get(f"{link_to_look}&page={page}", headers={"User-Agent": header})
            soup = BeautifulSoup(next_page.text, "html.parser")

        for article in soup.find_all("article"):
            mileage = article.find("dd", {"data-parameter": "mileage"})
            fuel_type = article.find("dd", {"data-parameter": "fuel_type"})
            gearbox = article.find("dd", {"data-parameter": "gearbox"})
            year = article.find("dd", {"data-parameter": "year"})
            price = article.find("h3", class_=price_pointer)
            title = article.find("h2", class_=title_pointer)
            link = article.find("a")
            extra_data = article.find("p", class_=extra_data_pointer)
            engine_l = engine_hp = extra_data_text = ""
            car_image = article.find("img")["src"] if article.find("img") else ""

            if mileage is None or price is None or fuel_type is None or gearbox is None or year is None:
                debug_print("[DEBUG] Skipping article due to missing data: on link", {
                    "link": link["href"] if link else "",
                    "mileage": mileage,
                    "price": price,
                    "fuel_type": fuel_type,
                    "gearbox": gearbox,
                    "year": year
                })
                continue

            if extra_data is not None and re.search(r"[•·]", extra_data.text):
                parts = [p.strip() for p in re.split(r"[•·]", extra_data.text.strip())]

                engine_l = None
                engine_hp = None
                extra_data_text = None

                for i, part in enumerate(parts):
                    if "cm3" in part.lower():
                        engine_l = part

                        remaining = parts[i + 1:]

                        if remaining and "km" in remaining[0].lower():
                            engine_hp = remaining[0]
                            remaining = remaining[1:]

                        if remaining:
                            extra_data_text = " • ".join(remaining)

                        break

                if engine_l is None:
                    for i, part in enumerate(parts):
                        if "km" in part.lower():
                            engine_hp = part
                            remaining = parts[i + 1:]

                            if remaining:
                                extra_data_text = " • ".join(remaining)

                            break

                    if engine_hp is None:
                        extra_data_text = " • ".join(parts)

            else:
                engine_l = None
                engine_hp = None
                extra_data_text = None
                        

            if mileage and price and fuel_type and gearbox and year: #after all data is collected
                
                # Mileage fix for mileages that aren't in thousands (example: 500 km -> 500 000 km)
                mileage_val = int(str(mileage.text.strip()).capitalize().replace(" ", "").replace("km", ""))
                mileage = mileage.text.strip()
                if mileage_val < 1000:
                    mileage = mileage.replace(" km", " 000 km")

                # Calculate points based on the collected data
                # Refer to point_calculator.py for the calculate_points function

                points = "N/A" # Points are going to get calculated now AFTER all the articles got collected to get dynamic range of data for rating

                #points = calculate_points(
                #    mileage,
                #    price.text.strip(),
                #    fuel_type.text.strip(),
                #    gearbox.text.strip(),
                #    year.text.strip(),
                #    engine_hp
                #)

                # Prepare data for extraction for csv by appending the array
                mileage_value = mileage.replace(" ", "‎ ")
                price_value = price.text.strip() + "zł"

                # Remove car image for CSV export
                if use_csv_instead:
                    car_image = None                        


                if not include_damaged_vehicles:
                    articles.append([
                        points,
                        mileage_value,
                        price_value,
                        fuel_type.text.strip(),
                        gearbox.text.strip(),
                        year.text.strip(),
                        engine_l,
                        engine_hp,
                        extra_data_text,
                        title.text.strip(),
                        link["href"] if link else "",
                        car_image
                    ])
                else:
                    damaged_articles.append([
                        points,
                        mileage_value,
                        price_value,
                        fuel_type.text.strip(),
                        gearbox.text.strip(),
                        year.text.strip(),
                        engine_l,
                        engine_hp,
                        extra_data_text,
                        "[D]! " + title.text.strip(),
                        link["href"] if link else "",
                        car_image
                    ])

    return