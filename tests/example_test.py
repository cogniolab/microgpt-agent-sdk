import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
import { Agent } from '../src/agent';
import { Memory } from '../src/memory';
import { MessageBus } from '../src/message-bus';

describe('Agent Core Functionality', () => {
  let agent: Agent;
  let memory: Memory;
  let messageBus: MessageBus;

  beforeEach(async () => {
    memory = new Memory({
      type: 'in-memory',
      maxSize: 1000,
    });

    messageBus = new MessageBus();

    agent = new Agent({
      name: 'test-agent',
      memory,
      messageBus,
      config: {
        timeout: 5000,
        maxRetries: 3,
        logLevel: 'debug',
      },
    });

    await agent.initialize();
  });

  afterEach(async () => {
    await agent.shutdown();
  });

  it('should process a simple message and generate response', async () => {
    const message = {
      type: 'query',
      content: 'What is 2 + 2?',
      metadata: { userId: 'test-user' },
    };

    const response = await agent.process(message);

    expect(response).toBeDefined();
    expect(response.type).toBe('response');
    expect(response.content).toBeTruthy();
  });

  it('should store and retrieve messages from memory', async () => {
    const testMessage = {
      id: 'msg-001',
      content: 'Test message',
      timestamp: Date.now(),
    };

    await memory.store('conversation:001', testMessage);
    const retrieved = await memory.retrieve('conversation:001');

    expect(retrieved).toEqual(testMessage);
  });

  it('should handle concurrent agent operations', async () => {
    const messages = Array.from({ length: 5 }, (_, i) => ({
      type: 'query',
      content: `Query ${i + 1}`,
      id: `msg-${i + 1}`,
    }));

    const results = await Promise.all(
      messages.map(msg => agent.process(msg))
    );

    expect(results).toHaveLength(5);
    results.forEach(result => {
      expect(result.type).toBe('response');
    });
  });

  it('should emit events through message bus', async () => {
    const eventListener = jest.fn();
    messageBus.subscribe('agent:ready', eventListener);

    await agent.start();

    expect(eventListener).toHaveBeenCalled();
  });

  it('should handle errors gracefully', async () => {
    const invalidMessage = {
      type: 'unknown',
      content: null,
    };

    const response = await agent.process(invalidMessage);

    expect(response.type).toBe('error');
    expect(response.error).toBeDefined();
  });

  it('should respect timeout configuration', async () => {
    const slowAgent = new Agent({
      name: 'slow-agent',
      memory,
      messageBus,
      config: { timeout: 100 },
    });

    await expect(
      slowAgent.process({
        type: 'query',
        content: 'This should timeout',
      })
    ).rejects.toThrow('Operation timeout');
  });

  it('should maintain context across sequential operations', async () => {
    const context = { sessionId: 'session-001' };

    await agent.setContext(context);
    await agent.process({ type: 'query', content: 'First query' });
    await agent.process({ type: 'query', content: 'Second query' });

    const retrievedContext = agent.getContext();
    expect(retrievedContext.sessionId).toBe('session-001');
  });
});