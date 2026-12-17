/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ISL_INTERRUPTION_EXPERIMENT_H
#define ISL_INTERRUPTION_EXPERIMENT_H

#include <cstdint>
#include <fstream>
#include <stdexcept>
#include <string>
#include "ns3/basic-simulation.h"
#include "ns3/error-model.h"
#include "ns3/exp-util.h"
#include "ns3/pointer.h"
#include "ns3/point-to-point-laser-net-device.h"
#include "ns3/simulator.h"
#include "ns3/topology-satellite-network.h"

namespace ns3 {

/** Discard every received frame while enabled, without consuming random numbers. */
class IslInterruptionErrorModel : public ErrorModel {
public:
    static TypeId GetTypeId() {
        static TypeId tid = TypeId("ns3::IslInterruptionErrorModel")
            .SetParent<ErrorModel>().AddConstructor<IslInterruptionErrorModel>();
        return tid;
    }
private:
    bool DoCorrupt(Ptr<Packet>) override { return IsEnabled(); }
    void DoReset() override {}
};

/**
 * Schedule one optional bidirectional ISL interruption in a single simulator process.
 *
 * Forwarding continues to follow the configured routing schedule during the outage.
 */
class IslInterruptionExperiment {
public:
    /** Read experiment settings, attach enabled traces, and schedule interruption events. */
    IslInterruptionExperiment(Ptr<BasicSimulation> simulation, Ptr<TopologySatelliteNetwork> topology)
        : m_simulation(simulation), m_topology(topology) {
        m_outage = parse_boolean(simulation->GetConfigParamOrDefault("enable_isl_interruption", "false"));
        int64_t a = ReadInteger("isl_interruption_node_a", "-1");
        int64_t b = ReadInteger("isl_interruption_node_b", "-1");
        int64_t start = ReadInteger("isl_interruption_start_ns", "0");
        int64_t duration = ReadInteger("isl_interruption_duration_ns", "0");
        if (!m_outage) { return; }
        if (simulation->IsDistributedEnabled()) {
            throw std::invalid_argument("ISL interruptions require a single simulator process.");
        }
        if (a < 0 || b < 0 || a == b ||
            static_cast<size_t>(a) >= topology->GetSatellites().size() ||
            static_cast<size_t>(b) >= topology->GetSatellites().size() ||
            start <= 0 || duration <= 0 || start >= simulation->GetSimulationEndTimeNs() ||
            duration >= simulation->GetSimulationEndTimeNs() - start) {
            throw std::invalid_argument("Set valid, distinct ISL endpoint nodes and positive interruption times ending before the simulation ends.");
        }
        m_a = static_cast<uint32_t>(a);
        m_b = static_cast<uint32_t>(b);
        Ptr<PointToPointLaserNetDevice> deviceA = FindIsl(m_a, m_b);
        Ptr<PointToPointLaserNetDevice> deviceB = FindIsl(m_b, m_a);
        m_errorA = InstallLossModel(deviceA);
        m_errorB = InstallLossModel(deviceB);
        deviceA->TraceConnectWithoutContext("PhyRxDrop", MakeCallback(&IslInterruptionExperiment::DropAtA, this));
        deviceB->TraceConnectWithoutContext("PhyRxDrop", MakeCallback(&IslInterruptionExperiment::DropAtB, this));
        Open(m_events, "isl_interruption_events.csv", "time_ns,event,node_a,node_b\n");
        Open(m_drops, "isl_interruption_drops.csv", "time_ns,from_node,to_node,frame_bytes\n");
        Simulator::Schedule(NanoSeconds(start), &IslInterruptionExperiment::SetInterrupted, this, true);
        Simulator::Schedule(NanoSeconds(start + duration), &IslInterruptionExperiment::SetInterrupted, this, false);
    }

    /** Check that the interruption completed and close its logs. */
    void Finalize() {
        if (m_outage) {
            if (m_eventCount != 2) { throw std::runtime_error("The interruption did not start and end."); }
            m_events.close();
            m_drops.close();
        }
    }

private:
    int64_t ReadInteger(const std::string& key, const std::string& fallback) {
        std::string value = m_simulation->GetConfigParamOrDefault(key, fallback);
        size_t used = 0;
        int64_t number = std::stoll(value, &used);
        if (used != value.size()) { throw std::invalid_argument("Invalid integer: " + key); }
        return number;
    }
    void Open(std::ofstream& output, const std::string& name, const std::string& header) {
        output.exceptions(std::ios::badbit | std::ios::failbit);
        output.open(m_simulation->GetLogsDir() + "/" + name);
        output << header;
    }
    Ptr<PointToPointLaserNetDevice> FindIsl(uint32_t from, uint32_t to) {
        Ptr<Node> node = m_topology->GetNodes().Get(from);
        for (uint32_t i = 0; i < node->GetNDevices(); ++i) {
            Ptr<PointToPointLaserNetDevice> device = DynamicCast<PointToPointLaserNetDevice>(node->GetDevice(i));
            if (!device || !device->GetChannel()) { continue; }
            Ptr<Channel> channel = device->GetChannel();
            for (uint32_t j = 0; j < channel->GetNDevices(); ++j) {
                if (channel->GetDevice(j)->GetNode()->GetId() == to) { return device; }
            }
        }
        throw std::invalid_argument("Configured ISL does not exist.");
    }
    Ptr<IslInterruptionErrorModel> InstallLossModel(Ptr<PointToPointLaserNetDevice> device) {
        PointerValue previous;
        device->GetAttribute("ReceiveErrorModel", previous);
        if (previous.GetObject()) { throw std::runtime_error("Refusing to replace an existing ISL error model."); }
        Ptr<IslInterruptionErrorModel> model = CreateObject<IslInterruptionErrorModel>();
        model->Disable();
        device->SetReceiveErrorModel(model);
        return model;
    }
    void SetInterrupted(bool interrupted) {
        if (interrupted) { m_errorA->Enable(); m_errorB->Enable(); }
        else { m_errorA->Disable(); m_errorB->Disable(); }
        m_active = interrupted;
        ++m_eventCount;
        m_events << Simulator::Now().GetNanoSeconds() << "," << (interrupted ? "down" : "up")
                 << "," << m_a << "," << m_b << "\n";
    }
    void DropAtA(Ptr<const Packet> packet) { RecordDrop(packet, m_b, m_a); }
    void DropAtB(Ptr<const Packet> packet) { RecordDrop(packet, m_a, m_b); }
    void RecordDrop(Ptr<const Packet> packet, uint32_t from, uint32_t to) {
        if (m_active) {
            m_drops << Simulator::Now().GetNanoSeconds() << "," << from << "," << to << "," << packet->GetSize() << "\n";
        }
    }

    Ptr<BasicSimulation> m_simulation;
    Ptr<TopologySatelliteNetwork> m_topology;
    Ptr<IslInterruptionErrorModel> m_errorA, m_errorB;
    bool m_outage = false, m_active = false;
    uint32_t m_a = 0, m_b = 0, m_eventCount = 0;
    std::ofstream m_events, m_drops;
};

} // namespace ns3
#endif
