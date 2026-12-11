import { describe, expect, it } from "vitest";
import { decodeBuffers } from "./utils";

describe("decodeBuffers", () => {
  it("decodes a parsed comm message's base64 buffers into DataViews", () => {
    const msg = decodeBuffers({ content: { comm_id: "c1" }, buffers: ["AQI="] });

    expect(msg.content).toEqual({ comm_id: "c1" });
    expect(msg.buffers).toHaveLength(1);
    expect(msg.buffers[0]).toBeInstanceOf(DataView);
    expect(new Uint8Array(msg.buffers[0].buffer)).toEqual(new Uint8Array([1, 2]));
  });
});
