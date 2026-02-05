import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts.chat import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
# from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_tavily.tavily_search import TavilySearch, TavilySearchInput
from langchain_core.utils.function_calling import convert_to_openai_function
from IPython import embed
from langchain_core.globals import set_debug
from langchain.tools import tool
from langchain_core.output_parsers.openai_tools import JsonOutputToolsParser
from langchain_classic.agents.output_parsers.openai_tools import OpenAIToolsAgentOutputParser
from langchain_core.agents import AgentFinish
from langchain_classic.agents.agent import AgentExecutor
from pydantic import BaseModel, Field
from langchain_community.utilities.tavily_search import TavilySearchAPIWrapper
from langchain_core.tools.structured import StructuredTool


from dotenv import load_dotenv
load_dotenv()

#-------------- Chat Prompt Template ---------------------#
template = ChatPromptTemplate([
    ("system","Você é um assistente de pesquisa na internet que retorna resultados relevantes e atuais."\
    "Use suas tools para a resposta final."),
    ("placeholder", "{history}"),
    ("human", "{user_input}"),
])

chat_model = ChatOpenAI(
    model_name="gpt-4.1-mini",
    temperature=0.7,
    openai_api_key=os.getenv("OPENAI_API_KEY"),)


#-------------- Tavily Search ---------------------#
tavily = TavilySearch(
    max_results=5,
    topic="general",
    search_depth="advanced",
)

class TavilyArgsSchema(BaseModel):
    query: str = Field(description="A query a ser pesquisada na internet.")
@tool
def pesquisa(query: str):
    """ Use esta tool para realizar uma pesquisa na internet. Retorne a resposta da pesquisa realizada"""
    x=tavily.invoke({"query": query})
    print(x)
    return x

pesquisa2 = StructuredTool(
    name="pesquisa",
    description="Use esta tool para realizar uma pesquisa na internet. Retorne a resposta da pesquisa realizada",
    args_schema=TavilyArgsSchema,
    func=TavilySearchAPIWrapper().results,)

embed()

#se não tiver o OpenAIToolsAgentOutputParser, o roteamento vai dar erro desse jeito.
#ou refazer o roteamento desconsiderando as classes AgentFinish e AgentToolCall.
# def roteamento(resposta):
#     if resposta.tool_calls == []:
#         return resposta.content
#     else:
#         return tool_run[resposta.tool_calls[0]["name"]].run(tool_input=resposta.tool_calls[0]["args"]["query"])
def roteamento(resposta):
    if isinstance(resposta, AgentFinish):
        return resposta.return_values["output"]
    else:
        return tool_run[resposta[0].tool].run(tool_input=resposta[0].tool_input)

functions = [pesquisa2]
tool_list = [convert_to_openai_function(f) for f in functions]
tool_run = {f.name: f for f in functions}


chat_concatenador = ChatPromptTemplate([
    ("system","""Você é um especialista em concatenar e resumir resultados.
      O input será uma lista de tuplas (texto, pontuação). Use os textos,
      considerando a pontuação de cada texto, para criar um resumo
      conciso e relevante."""),
    ("human", "{concat}"),
])

# def concatenar(inputs):
#     concat=[]
    
#     for i in inputs["results"]:
#         concat.append((i["content"], i["score"]))

#     return concat
def concatenar2(inputs):
    concat=[]
    
    for i in inputs:
        concat.append((i["content"], i["score"]))

    return concat

chain = template | chat_model.bind_tools(tools=tool_list) | OpenAIToolsAgentOutputParser()|roteamento #| concatenar | chat_concatenador | chat_model | StrOutputParser()
chain2 = template | chat_model.bind_tools(tools=tool_list) | OpenAIToolsAgentOutputParser()|roteamento | concatenar2 | chat_concatenador | chat_model | StrOutputParser()
pergunta = input("Digite sua pergunta: ")
set_debug(True)
resposta = chain2.invoke({"user_input": pergunta})
print(resposta)
embed()

