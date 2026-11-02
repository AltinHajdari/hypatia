/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef TCP_TRANSMISSION_ID_TAG_H
#define TCP_TRANSMISSION_ID_TAG_H

#include <cstdint>
#include "ns3/tag.h"

namespace ns3 {

/** Identify one data transmission, including a distinct ID for every retry.
 * Packet tags are simulator metadata and do not add bytes to the network frame.
 */
class TcpTransmissionIdTag : public Tag {
public:
    static TypeId GetTypeId() {
        static TypeId tid = TypeId("ns3::TcpTransmissionIdTag")
            .SetParent<Tag>().AddConstructor<TcpTransmissionIdTag>();
        return tid;
    }

    TcpTransmissionIdTag() = default;
    explicit TcpTransmissionIdTag(uint64_t id) : m_id(id) {}

    TypeId GetInstanceTypeId() const override { return GetTypeId(); }
    uint32_t GetSerializedSize() const override { return sizeof(m_id); }
    void Serialize(TagBuffer buffer) const override { buffer.WriteU64(m_id); }
    void Deserialize(TagBuffer buffer) override { m_id = buffer.ReadU64(); }
    void Print(std::ostream& output) const override { output << m_id; }
    uint64_t GetId() const { return m_id; }

private:
    uint64_t m_id = 0;
};

} // namespace ns3
#endif
