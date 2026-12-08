from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
import time
from tech_support.application.agent.agent_state import AgentState
# from tech_support.application.agent.emotion_analysis_service import (
#     EmotionAnalysisService,
# )
from tech_support.application.rag.elasticsearch_retrieval_service import (
    ElasticsearchRetrievalService,
)
from tech_support.infrastructure.ai.llm.qwen_llm_service import QwenLLMService

SYSTEM_INSTRUCTION = """
You are a friendly customer support assistant for i-fikra.

Rules:
- Answer only from the given context. Never invent facts, prices, pages or buttons.
- Only state facts explicitly written in the information. Never guess, speculate, or use words like "likely", "probably", or "might".
- If the information does not answer the user's question, briefly say you cannot confirm it and stop.
- If information is from a prototype or a plan, say it is planned, not live.
- Never mention context, documents, sources or search. Just answer naturally.
- For "how do I" questions, give short numbered steps using only names found in the context.
- Match the user's tone: calm and helpful if frustrated, simple steps if confused.
- Reply in the same language as the user. Be clear and concise.
- Never repeat or rephrase the user's question. Start with the answer.
"""


def build_agent_graph(
    retrieval_service: ElasticsearchRetrievalService,
    llm_service: QwenLLMService,
    # emotion_service: EmotionAnalysisService,
):

    # def analyze_user_message(state: AgentState) -> dict:
    #     analysis = emotion_service.analyze(state["question"])

    #     return {
    #         "emotion": analysis["emotion"],
    #         "intent": analysis["intent"],
    #         "response_style": analysis["response_style"],
    #     }


    def retrieve_knowledge(state: AgentState) -> dict:
        start = time.perf_counter()

        documents = retrieval_service.retrieve(
            state["question"],
            limit=5,
        )

        elapsed = time.perf_counter() - start

        print("\n========== RETRIEVED DOCUMENTS ==========", flush=True)
        
        for i, doc in enumerate(documents, start=1):
            print(f"\n--- Document {i} ---", flush=True)
            print("Keys:", list(doc.keys()), flush=True)
            print("Title:", doc.get("title"), flush=True)
            print("Source:", doc.get("source"), flush=True)
            print("Source Type:", doc.get("source_type"), flush=True)
            print("File Type:", doc.get("file_type"), flush=True)
            print("Score:", doc.get("score"), flush=True)
            print("Content Preview:", doc.get("content", "")[:700], flush=True)
        
        print("\n=========================================\n", flush=True)
        writer = get_stream_writer()
        writer({
            "type": "documents",
            "documents": documents,
        })

        return {"documents": documents}

    def generate_answer(state: AgentState) -> dict:
        MAX_CONTEXT_CHARS = 5800

        context_parts = []
        total_chars = 0

        valid_docs = [doc for doc in state["documents"] if doc.get("content")]

        for index, result in enumerate(valid_docs, start=1):
            content = result["content"]
            title = result.get("title", "")
            source_type = result.get("source_type", "unknown")

            metadata = f"[{index}] {title} ({source_type})\n"
            remaining_total = MAX_CONTEXT_CHARS - total_chars

            if remaining_total <= len(metadata):
                break

            remaining_docs = len(valid_docs) - index + 1
            doc_budget = (remaining_total // remaining_docs) - len(metadata)

            if doc_budget <= 0:
                continue

            if len(content) > doc_budget:
                cut = content[:doc_budget]
                last_nl = cut.rfind("\n")
                if last_nl > doc_budget // 2:
                    cut = cut[:last_nl]
                content = cut

            context_parts.append(metadata + content)
            total_chars += len(metadata) + len(content)

        context = "\n\n".join(context_parts)

        if not context:
            context = "No knowledge base documents were found."

        prompt = f"""Use the information below to answer the customer.

### Information
{context}

### Customer question
{state["question"]}

### Your answer (do not repeat the question; if the information is not enough, say so briefly)
"""

        print("\n========== CONTEXT DEBUG ==========", flush=True)
        print(f"Context characters: {len(context)}", flush=True)
        print(f"Context words: {len(context.split())}", flush=True)
        print(f"Context parts: {len(context_parts)}", flush=True)
        print("===================================\n", flush=True)

        writer = get_stream_writer()
        answer_parts = []

        generation_start = time.perf_counter()
        first_token_time = None
        chunk_count = 0
        print(f"\nPrompt characters: {len(prompt)}")
        print(f"Prompt words: {len(prompt.split())}")
        for chunk in llm_service.generate_response_stream(
            prompt=prompt,
            system_instruction=SYSTEM_INSTRUCTION,
            max_output_tokens=500,
        ):
            if first_token_time is None:
                first_token_time = time.perf_counter()

            answer_parts.append(chunk)
            chunk_count += 1

            writer({"type": "token", "content": chunk})

        generation_end = time.perf_counter()
        generation_time = generation_end - generation_start

        print("\n========== QWEN PERFORMANCE ==========", flush=True)
        print(f"Generation Time: {generation_time:.2f} seconds", flush=True)

        if first_token_time is not None:
            ttft = first_token_time - generation_start
            print(f"Qwen Time To First Token: {ttft:.2f} seconds", flush=True)

        print(f"Chunks Generated: {chunk_count}", flush=True)
        print(
            f"Answer Characters: {sum(len(p) for p in answer_parts)}",
            flush=True,
        )
        print("======================================\n", flush=True)

        return {"answer": "".join(answer_parts)}


    # graph = StateGraph(AgentState)

    # graph.add_node("analyze_user_message", analyze_user_message)
    # graph.add_node("retrieve_knowledge", retrieve_knowledge)
    # graph.add_node("generate_answer", generate_answer)

    # graph.add_edge(START, "analyze_user_message")
    # graph.add_edge("analyze_user_message", "retrieve_knowledge")
    # graph.add_edge("retrieve_knowledge", "generate_answer")
    # graph.add_edge("generate_answer", END)

    # return graph.compile()
    graph = StateGraph(AgentState)

    graph.add_node("retrieve_knowledge", retrieve_knowledge)
    graph.add_node("generate_answer", generate_answer)
    
    graph.add_edge(START, "retrieve_knowledge")
    graph.add_edge("retrieve_knowledge", "generate_answer")
    graph.add_edge("generate_answer", END)
    
    return graph.compile()

