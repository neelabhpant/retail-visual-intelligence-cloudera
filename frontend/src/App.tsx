import { useState } from "react";
import { FLEET_STORES } from "./data/fleetData";
import type { FleetStore } from "./data/fleetData";
import FleetDashboard from "./components/FleetDashboard";
import StoreView from "./components/StoreView";

type AppView = "fleet" | "store";

export default function App() {
  const [view, setView] = useState<AppView>("fleet");
  const [selectedStore, setSelectedStore] = useState<FleetStore | null>(null);

  const handleEnterStore = (storeId: string) => {
    const store = FLEET_STORES.find((s) => s.id === storeId);
    if (store) {
      setSelectedStore(store);
      setView("store");
    }
  };

  const handleBackToFleet = () => {
    setSelectedStore(null);
    setView("fleet");
  };

  if (view === "store" && selectedStore) {
    return <StoreView store={selectedStore} onBack={handleBackToFleet} />;
  }

  return <FleetDashboard onEnterStore={handleEnterStore} />;
}
