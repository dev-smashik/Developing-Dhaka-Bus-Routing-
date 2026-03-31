import scrapy

class BusRouteItem(scrapy.Item):
    name = scrapy.Field()
    route_type = scrapy.Field()
    stops = scrapy.Field()
