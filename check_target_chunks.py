from tech_support.infrastructure.external_services.elasticsearch_client import ElasticsearchClient

es = ElasticsearchClient()
es.connect()

mapping = es.client.indices.get_mapping(
    index="customer_support_knowledge"
)

properties = mapping["customer_support_knowledge"]["mappings"]["properties"]

print("\n========== INDEX FIELD MAPPING ==========")

for field in ["source", "title", "content"]:
    print(f"\n{field}:")
    print(properties.get(field))

print("\n========== SEARCH FOR DIVISIONS ==========")

response = es.client.search(
    index="customer_support_knowledge",
    query={
        "multi_match": {
            "query": "divisions",
            "fields": ["source", "title", "content"]
        }
    },
    size=15
)

for hit in response["hits"]["hits"]:
    source = hit["_source"]
    print("\nTitle:", source.get("title"))
    print("Source:", source.get("source"))
    print("Content:", source.get("content", "")[:400])

print("\nTotal:", response["hits"]["total"]["value"])
