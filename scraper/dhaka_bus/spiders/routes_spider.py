import scrapy
import json
from bs4 import BeautifulSoup
import re
from dhaka_bus.items import BusRouteItem

class RoutesSpider(scrapy.Spider):
    name = "routes"
    allowed_domains = ["dhakatc.com"]
    start_urls = ["https://dhakatc.com/data/localbus.json"]

    def parse(self, response):
        data = json.loads(response.text)
        buses = data.get("data", [])
        
        for bus in buses:
            # Output from JSON is an array of 2 elements per bus:
            # bus[0] = "Bus Name <br>(Bengali Name) <br><br> <img ...>"
            # bus[1] = "<b>Route:</b> Stop 1 ⇄ Stop 2 ⇄ ... <hr> <b>Type:</b> ..."
            
            # 1. Parse Name
            name_soup = BeautifulSoup(bus[0], "html.parser")
            # Get text before the first <br> or just clean it up
            raw_name = name_soup.get_text(separator=" ", strip=True)
            # Example: "Achim Paribahan (অছিম পরিবহন)"
            # Let's clean up extra spaces
            clean_name = re.sub(r'\s+', ' ', raw_name).strip()
            
            # 2. Parse Route Details
            info_soup = BeautifulSoup(bus[1], "html.parser")
            info_text = info_soup.get_text(separator=" ", strip=True)
            
            # Extract Route string
            route_match = re.search(r'Route:\s*(.*?)(?:Type:|Time:|$)', info_text, re.IGNORECASE)
            stops = []
            if route_match:
                # Split by the double arrow icon or common separators
                raw_route = route_match.group(1).replace('⇄', '-').replace('<->', '-')
                stops = [s.strip() for s in raw_route.split('-') if s.strip()]
            
            # Extract Type
            type_match = re.search(r'Type:\s*(.*?)(?:Time:|$)', info_text, re.IGNORECASE)
            route_type = type_match.group(1).strip() if type_match else "Local"
            
            item = BusRouteItem()
            item['name'] = clean_name
            item['stops'] = stops
            item['route_type'] = route_type
            
            yield item

