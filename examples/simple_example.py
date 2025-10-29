import { Anthropic } from "@anthropic-ai/sdk";

interface MemoryEntry {
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

interface AgentConfig {
  name: string;
  systemPrompt: string;
  maxMemoryEntries?: number;
}

class MicroGPTAgent {
  private client: Anthropic;
  private memory: MemoryEntry[] = [];
  private config: AgentConfig;
  private readonly MAX_MEMORY = 10;

  constructor(config: AgentConfig) {
    this.client = new Anthropic();
    this.config = {
      ...config,
      maxMemoryEntries: config.maxMemoryEntries || this.MAX_MEMORY,
    };
  }

  private trimMemory(): void {
    if (
      this.memory.length >
      (this.config.maxMemoryEntries || this.MAX_MEMORY)
    ) {
      this.memory = this.memory.slice(
        -(this.config.maxMemoryEntries || this.MAX_MEMORY)
      );
    }
  }

  private getConversationHistory(): Array<{
    role: "user" | "assistant";
    content: string;
  }> {
    return this.memory.map((entry) => ({
      role: entry.role,
      content: entry.content,
    }));
  }

  async process(userInput: string): Promise<string> {
    this.memory.push({
      role: "user",
      content: userInput,
      timestamp: new Date(),
    });

    try {
      const response = await this.client.messages.create({
        model: "claude-3-5-sonnet-20241022",
        max_tokens: 1024,
        system: this.config.systemPrompt,
        messages: this.getConversationHistory(),
      });

      const assistantMessage =
        response.content[0].type === "text" ? response.content[0].text : "";

      this.memory.push({
        role: "assistant",
        content: assistantMessage,
        timestamp: new Date(),
      });

      this.trimMemory();

      return assistantMessage;
    } catch (error) {
      console.error("Agent processing error:", error);
      throw error;
    }
  }

  getMemory(): MemoryEntry[] {
    return [...this.memory];
  }

  clearMemory(): void {
    this.memory = [];
  }

  getConfig(): AgentConfig {
    return { ...this.config };
  }
}

async function main(): Promise<void> {
  const agent = new MicroGPTAgent({
    name: "TechAssistant",
    systemPrompt:
      "You are a helpful technical assistant. Provide concise, practical solutions. Remember context from previous messages.",
    maxMemoryEntries: 8,
  });

  console.log("MicroGPT Agent initialized\n");

  const queries = [
    "What are the benefits of TypeScript?",
    "How does it compare to JavaScript?",
    "Give me a practical example combining both.",
  ];

  for (const query of queries) {
    console.log(`User: ${query}`);
    const response = await agent.process(query);
    console.log(`Agent: ${response}\n`);
  }

  console.log("Memory entries:", agent.getMemory().length);
}

main().catch(console.error);