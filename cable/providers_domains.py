#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Catalogue des domaines et fournisseurs d'IA tiers — ZOR V9.3.
Câblage dans la simulation pour le tick explicite (P-086).
Aucune assertion religieuse : inventaire technique uniquement.
"""

PROVIDERS = {
    "OpenAI": ["chatgpt.com", "platform.openai.com"],
    "Anthropic": ["claude.ai", "platform.claude.com"],
    "Google": ["gemini.google.com", "aistudio.google.com"],
    "xAI": ["grok.com", "x.ai"],
    "Microsoft": ["copilot.microsoft.com", "Azure AI"],
    "Meta": ["meta.ai", "ai.meta.com"],
    "Amazon": ["Bedrock"],
    "Perplexity": ["perplexity.ai", "docs.perplexity.ai"],
    "Hugging Face": ["huggingface.com"],
    "Inference Providers": [],
    "DeepSeek": ["chat.deepseek.com", "platform.deepseek.com"],
    "Alibaba (Qwen)": ["chat.qwen.ai", "Alibaba Cloud Model Studio"],
    "Moonshot (Kimi)": ["kimi.com", "platform.moonshot.cn"],
    "Zhipu (GLM)": ["chat.z.ai", "open.bigmodel.cn"],
    "Baidu (ERNIE)": ["yiyan.baidu.com", "cloud.baidu.com"],
    "ByteDance (Doubao)": ["doubao.com", "console Volcengine"],
    "Tencent (Hunyuan)": ["hunyuan.tencent.com", "console Tencent Cloud"],
}


def lister_domaines():
    """Retourne la liste plate de tous les domaines câblés."""
    domaines = []
    for provider, domains in PROVIDERS.items():
        for d in domains:
            if d:
                domaines.append(d)
    return domaines


def compter_fournisseurs():
    return len(PROVIDERS)


def compter_domaines():
    return len(lister_domaines())


if __name__ == "__main__":
    print(f"Fournisseurs : {compter_fournisseurs()}")
    print(f"Domaines : {compter_domaines()}")
    for p, ds in PROVIDERS.items():
        print(f"  {p}: {ds if ds else '(aucun domaine URL)'}")
