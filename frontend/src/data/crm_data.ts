export interface ClientHolding {
  valor: string;
  mic: string;
  ticker: string;
  name: string;
  sector: string;
  current_weight: number;
  target_weight: number;
  drift: number;
  market_value_chf: number;
  is_conflict: boolean;
}

export interface ClientAlert {
  type: string;
  severity: string;
  title: string;
  description: string;
}

export interface ClientProposedSwap {
  conflict_stock: string;
  recommended_replacement: string;
  replacement_name: string;
  reason: string;
  narratives: {
    analytical: string;
    inspiring: string;
  };
}

export interface CRMClientProfile {
  client_id: string;
  name: string;
  risk_profile: string;
  esg_focus: string;
  mandate_rules: string[];
  background: string;
  active_alerts: ClientAlert[];
  portfolio: {
    total_value_chf: number;
    holdings: ClientHolding[];
  };
  proposed_swap: ClientProposedSwap;
}

export const CRM_DATA: Record<string, CRMClientProfile> = {
  schneider: {
    client_id: "schneider",
    name: "Dr. Beat Schneider",
    risk_profile: "Balanced",
    esg_focus: "Medium (Avoids controversy)",
    mandate_rules: [
      "No direct weapons or tobacco exposure",
      "Sector limit: Pharma & Biotech maximum 25% of portfolio"
    ],
    background: "Former executive at a Swiss pharma enterprise. Prefers precision and analytical arguments. High sensitivity to compliance and corporate governance.",
    active_alerts: [
      {
        type: "news_trigger",
        severity: "high",
        title: "Pharma Regulatory Shutdown",
        description: "Global Pharma Corp (GPC) faced an immediate FDA recall on its primary line of products, leading to a projected 30% drop in revenue."
      }
    ],
    portfolio: {
      total_value_chf: 2500000,
      holdings: [
        {
          valor: "VAL1002",
          mic: "XSWX",
          ticker: "GPC",
          name: "Global Pharma Corp",
          sector: "Healthcare",
          current_weight: 12.5,
          target_weight: 10.0,
          drift: 2.5,
          market_value_chf: 312500,
          is_conflict: true
        },
        {
          valor: "VAL2001",
          mic: "XSWX",
          ticker: "NESN",
          name: "Nestle SA",
          sector: "Consumer Goods",
          current_weight: 25.0,
          target_weight: 25.0,
          drift: 0.0,
          market_value_chf: 625000,
          is_conflict: false
        },
        {
          valor: "VAL3005",
          mic: "XSWX",
          ticker: "NOVN",
          name: "Novartis AG",
          sector: "Healthcare",
          current_weight: 10.0,
          target_weight: 10.0,
          drift: 0.0,
          market_value_chf: 250000,
          is_conflict: false
        },
        {
          valor: "VAL4002",
          mic: "XSWX",
          ticker: "CSGN",
          name: "UBS Group AG",
          sector: "Financials",
          current_weight: 52.5,
          target_weight: 55.0,
          drift: -2.5,
          market_value_chf: 1312500,
          is_conflict: false
        }
      ]
    },
    proposed_swap: {
      conflict_stock: "GPC",
      recommended_replacement: "SBT",
      replacement_name: "Swiss Biotech Fund",
      reason: "Swapping the regulatory-stricken Global Pharma Corp for the diversified Swiss Biotech Fund maintains your sector exposure to Healthcare/Biotech while eliminating individual corporate regulatory risk.",
      narratives: {
        analytical: "Dr. Schneider, we suggest reallocating the 12.5% position in Global Pharma Corp to the Swiss Biotech Fund (SBT). The recent FDA recalls for GPC introduce tail-risk. Swiss Biotech Fund historical volatility is 4.2% lower with comparable upside, maintaining sector exposure while reducing single-stock correlation risk.",
        inspiring: "Dr. Schneider, aligning with your career-long dedication to Swiss innovation, we recommend transitioning your holdings from GPC into the Swiss Biotech Fund. This pivot channels capital into the next generation of pioneering Swiss biotech research, fostering local scientific breakthrough while securing a stable future for your portfolio."
      }
    }
  },
  huber: {
    client_id: "huber",
    name: "Thomas Huber",
    risk_profile: "Growth",
    esg_focus: "High ESG (Reforestation, Green Energy)",
    mandate_rules: [
      "Strict exclusion of fossil fuel extraction and coal power",
      "Minimum 15% allocation to impact or climate-focused assets"
    ],
    background: "Tech entrepreneur with a passion for environmental sustainability. Cares deeply about active impact and reforestation projects.",
    active_alerts: [
      {
        type: "esg_violation",
        severity: "medium",
        title: "Fossil Fuel Exposure",
        description: "EcoPower Corp recently acquired a minor coal-fired plant to supplement their grid, violating your strict fossil fuel exclusion mandate."
      }
    ],
    portfolio: {
      total_value_chf: 4100000,
      holdings: [
        {
          valor: "VAL8001",
          mic: "XSWX",
          ticker: "EPC",
          name: "EcoPower Corp",
          sector: "Utilities",
          current_weight: 8.0,
          target_weight: 10.0,
          drift: -2.0,
          market_value_chf: 328000,
          is_conflict: true
        },
        {
          valor: "VAL9002",
          mic: "XSWX",
          ticker: "ROG",
          name: "Roche Holding AG",
          sector: "Healthcare",
          current_weight: 30.0,
          target_weight: 25.0,
          drift: 5.0,
          market_value_chf: 1230000,
          is_conflict: false
        },
        {
          valor: "VAL9005",
          mic: "XSWX",
          ticker: "ZURN",
          name: "Zurich Insurance Group",
          sector: "Financials",
          current_weight: 35.0,
          target_weight: 35.0,
          drift: 0.0,
          market_value_chf: 1435000,
          is_conflict: false
        },
        {
          valor: "VAL9009",
          mic: "XPAR",
          ticker: "OR",
          name: "L'Oreal SA",
          sector: "Consumer Goods",
          current_weight: 27.0,
          target_weight: 30.0,
          drift: -3.0,
          market_value_chf: 1107000,
          is_conflict: false
        }
      ]
    },
    proposed_swap: {
      conflict_stock: "EPC",
      recommended_replacement: "GRF",
      replacement_name: "Global Reforestation Fund",
      reason: "Replacing EcoPower Corp (which violated the coal exclusion policy) with the Global Reforestation Fund complies with your environmental mandate and supports tangible forestry carbon offset projects.",
      narratives: {
        analytical: "Mr. Huber, we advise divestment from EcoPower Corp (EPC) due to its recent coal plant acquisition, which breaches your ESG policy. We propose moving the 8.0% position into the Global Reforestation Fund (GRF). GRF has a AA ESG rating and offers direct equity exposure to timberlands yielding 5.8% annualized returns, while removing fossil fuel compliance drift.",
        inspiring: "Mr. Huber, let's take your portfolio's green mandate to the next level. In response to EcoPower's pivot to coal, we recommend moving your funds to the Global Reforestation Fund. By investing in live forestry assets, your capital directly funds the reforestation of degraded ecosystems, transforming trees into carbon sinks and growing your legacy alongside the forests."
      }
    }
  },
  raeber: {
    client_id: "raeber",
    name: "Renate Räber",
    risk_profile: "Balanced",
    esg_focus: "Standard (Neutral)",
    mandate_rules: [
      "Maximum USA equity exposure: 20%",
      "Mandate drift threshold: +-2.0 percentage points"
    ],
    background: "Retired corporate CFO. Focuses heavily on allocation compliance, drift statistics, and tracking error. Prefers data-heavy, analytical summaries.",
    active_alerts: [
      {
        type: "mandate_drift",
        severity: "high",
        title: "USA Technology Allocation Drift",
        description: "Due to a surge in US tech stocks, your current USA Tech position has drifted to 24.5%, exceeding the 20% limit by 4.5 percentage points."
      }
    ],
    portfolio: {
      total_value_chf: 6200000,
      holdings: [
        {
          valor: "VAL6001",
          mic: "XNAS",
          ticker: "MSFT",
          name: "Microsoft Corp",
          sector: "Technology",
          current_weight: 24.5,
          target_weight: 20.0,
          drift: 4.5,
          market_value_chf: 1519000,
          is_conflict: true
        },
        {
          valor: "VAL6002",
          mic: "XSWX",
          ticker: "SGSN",
          name: "SGS SA",
          sector: "Industrials",
          current_weight: 35.5,
          target_weight: 40.0,
          drift: -4.5,
          market_value_chf: 2201000,
          is_conflict: false
        },
        {
          valor: "VAL6003",
          mic: "XSWX",
          ticker: "LONN",
          name: "Lonza Group AG",
          sector: "Healthcare",
          current_weight: 40.0,
          target_weight: 40.0,
          drift: 0.0,
          market_value_chf: 2480000,
          is_conflict: false
        }
      ]
    },
    proposed_swap: {
      conflict_stock: "MSFT",
      recommended_replacement: "EUST",
      replacement_name: "Euro Stoxx Tech ETF",
      reason: "Trimming the Microsoft position by 4.5% re-aligns your US asset exposure with the 20% mandate limit. Reinvesting that 4.5% into the Euro Stoxx Tech ETF preserves your tech sector exposure while ensuring geographic mandate compliance.",
      narratives: {
        analytical: "Mrs. Räber, your portfolio has a 4.5pp upward drift in USA Tech (Microsoft) violating the 20.0% mandate cap. We recommend selling Microsoft down to 20% and redirecting the excess 4.5% into the Euro Stoxx Tech ETF (EUST). This action eliminates the mandate violation while maintaining tech sector exposure with a tracking error under 1.1%.",
        inspiring: "Mrs. Räber, to preserve the balanced geographical anchor of your assets, we propose rebalancing your Microsoft outperformance. By transitioning the excess 4.5% tech exposure to the Euro Stoxx Tech ETF, we lock in gains from the US tech rally and reinforce the stable, multi-currency foundation of your portfolio."
      }
    }
  },
  ammann: {
    client_id: "ammann",
    name: "Hans Ammann",
    risk_profile: "Growth",
    esg_focus: "Low Focus (Returns-oriented)",
    mandate_rules: [
      "Maximum allocation to emerging markets: 15%",
      "Target AI & Disruptive Tech allocation: 20%"
    ],
    background: "Retired hardware engineer. Strong believer in AI and automation. Values technological growth and is comfortable with higher volatility.",
    active_alerts: [
      {
        type: "allocation_underweight",
        severity: "medium",
        title: "AI Allocation Underweight",
        description: "Your current allocation to AI & Disruptive Tech is 15.0% due to cash drag, lagging your target allocation of 20% by 5 percentage points."
      }
    ],
    portfolio: {
      total_value_chf: 1800000,
      holdings: [
        {
          valor: "VAL7001",
          mic: "XNAS",
          ticker: "NVDA",
          name: "NVIDIA Corp",
          sector: "Technology",
          current_weight: 15.0,
          target_weight: 20.0,
          drift: -5.0,
          market_value_chf: 270000,
          is_conflict: true
        },
        {
          valor: "VAL7002",
          mic: "XSWX",
          ticker: "GEBN",
          name: "Geberit AG",
          sector: "Industrials",
          current_weight: 40.0,
          target_weight: 40.0,
          drift: 0.0,
          market_value_chf: 720000,
          is_conflict: false
        },
        {
          valor: "VAL7003",
          mic: "XSWX",
          ticker: "SREN",
          name: "Swiss Re AG",
          sector: "Financials",
          current_weight: 45.0,
          target_weight: 40.0,
          drift: 5.0,
          market_value_chf: 810000,
          is_conflict: false
        }
      ]
    },
    proposed_swap: {
      conflict_stock: "SREN",
      recommended_replacement: "NVDA",
      replacement_name: "NVIDIA Corp (Top-Up)",
      reason: "Reallocating 5% from Swiss Re AG (which has drifted upward) back into NVIDIA Corp top-up addresses the underweight position in AI and disruptive technology, aligning the portfolio back to target.",
      narratives: {
        analytical: "Mr. Ammann, your portfolio shows a 5.0% underweight deviation in AI technology. We suggest trimming Swiss Re (SREN) which is currently 5.0% overweight, and purchasing additional shares of NVIDIA Corp (NVDA). This transaction returns your portfolio to its target 20% AI asset mix, capitalizing on current market pricing.",
        inspiring: "Mr. Ammann, let's power your investments with the engine of computing's future. By trimming your traditional financials position, we can top up your investment in NVIDIA, bringing your AI allocation back to the targeted 20%. This ensures your portfolio remains positioned at the absolute forefront of the global cognitive revolution."
      }
    }
  }
};
