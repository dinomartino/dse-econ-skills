---
name: dse-econ-coverage
description: Check how much of the HKDSE Economics syllabus an exam paper, worksheet or whole mock set covers. Tags every question with the EDB 2025 syllabus key points and points (bundled list, never invented names), gives the key points, points and lesson hours covered, a per-topic and per-question breakdown with Know / Apply / Evaluate marks, the gaps, and a downloadable PDF report in English or Traditional Chinese (the paper's language unless the user picks the other; topic names follow the paper). Use whenever someone shares a DSE Economics paper, mock, test or worksheet (PDF, Word, text, pasted) and asks what it covers, what is missing, whether it is balanced, or for a coverage / syllabus report — for one paper or several papers of one mock set together.
---

# DSE Economics syllabus coverage

Tell a teacher (or student) how much of the HKDSE Economics syllabus a
paper covers, and what it leaves out. You decide which syllabus points
each question tests; the script `dsecov.py` (next to this file, with
`syllabus.json`) checks your codes, does all the counting and writes the
report. Topic names always come from `syllabus.json`, never from you.
The rules are those of the Econ Worksheet editor's coverage check, so a
paper gets the same report here as in the editor.

## What you give the user

Users are teachers and students in a chat. They do not code. They attach
or paste a paper (or several papers of one mock set) and expect **the
answer straight away**: no code, no questions, no explanation of method.

1. **Never ask.** Scope: what the user said ("only A to E", "Elective
   Part 2", "no elective"), else the default (`auto` = the Compulsory Part
   plus the one Elective Part the paper gives more marks to; students take
   one elective). Several files at once = one mock set, analysed together
   unless the user says otherwise; its marks are added up as printed.
   Paper names: "Paper 1", "Paper 2" (or what the files are called).
2. **Language.** Topic and key point names always follow the paper's
   language (a paper in both languages → English); the script decides it
   from the questions' words. Every other word of the report (headings,
   labels, sentences, notes, dates, page numbers, file name) and your
   chat reply follow the language the user picks: English or Chinese,
   **the paper's language unless the user asks for the other** ("report
   in English", "用中文出報告"). Then add `--report-lang en` or
   `--report-lang zh`; never ask which one. Your `why` notes stay in the
   paper's language.
3. **Reply** with the summary the script prints (lightly tidied, same
   language) and attach the PDF. Nothing else: no code, no file paths,
   no JSON. If the user asks "why is Q5 under Money supply?", answer in
   one or two sentences.

### In a coding tool (Claude Code, Codex, OpenCode …)

Same steps, run in the terminal. Save the report next to the paper (or
where the user says) and give its path.

## Workflow

Run everything from this folder (or call `python <folder>/dsecov.py`).
Never `pip install` or download anything; the AI sandboxes are offline.

1. **Questions out of the paper.**
   `python dsecov.py extract paper1.pdf paper2.docx -o questions.json`
   It splits numbered questions, gives one item per part (`3(a)`, `3(b)`;
   sub-parts (i), (ii) stay inside their part), reads "(4 marks)" /
   "（4分）", and gives multiple-choice questions 1 mark. **Check the
   result against the paper:** if items are missing, merged or the marks
   are wrong — or the PDF is a scan with no text, or the paper was pasted
   into the chat — read the paper yourself and write `questions.json` by
   hand (format below). Sub-parts with their own marks may be items of
   their own (`12(b)(ii)`). Reads .pdf, .docx, .txt, .md, .html and .json.
2. **Draft picks.** `python dsecov.py suggest questions.json -o mapping.json`
   fills `picks` from keywords with key-point codes. It is only a hint:
   it is often wrong and never gives point codes.
3. **Tag every item yourself** by the rules in "Tagging" below, with the
   codes in "The syllabus" (`python dsecov.py syllabus` prints the same
   list; `--excluded` prints what the guide says is NOT required).
4. **Report.**
   `python dsecov.py report mapping.json --pdf out/`
   (a folder: the PDF gets the editor's file name, e.g. "Mock 2026 -
   Syllabus coverage.pdf" / "Mock 2026 課程覆蓋報告.pdf"). Add `--scope …`
   if the user gave one, `--set "Mock 2026"` for the set's name,
   `--report-lang en|zh` if the user asked for a report language. If it
   prints errors (unknown code, item with no picks), fix `mapping.json`
   and run again. Several mapping files can be given
   at once (`report p1.json p2.json`): they are one set.
5. **Check, then reply.** Skim the PDF (or `--md report.md`): any item
   under an odd key point? Then reply as in "What you give the user".

### mapping.json

```json
{"set": "Mock 2026", "papers": [
  {"name": "Paper 1", "questions": [
    {"q": "1", "marks": 1, "text": "...", "picks": [
      {"code": "A.scarcity#choice-cost", "weight": "main", "band": "know", "conf": "high",
       "why": "Identify the opportunity cost of a choice."}]}]},
  {"name": "Paper 2", "questions": [
    {"q": "3(a)", "marks": 4, "text": "...", "stem": "...", "picks": [
      {"code": "C.intervention#price", "weight": "main", "band": "apply", "conf": "high", "why": "..."},
      {"code": "E.efficiency#deviations", "weight": "also", "band": "apply", "conf": "medium", "why": "..."}]}]}]}
```

One item = one place that earns its own marks (a multiple-choice
question, a part, or a sub-part with its own marks); `3(a)` and `3(b)`
are two items of question 3. `text` / `stem` are optional (they decide
the language). `marks` may be missing (then 0). `questions.json` from
step 1 already has this shape; you only fill `picks`. Shorthand:
`"topics": ["C.ped#arc", "C.ped#revenue"]` = first main, the rest also.

If the paper says which topics it covers (an Econ Worksheet editor file
keeps it as `topicScope`, or the user tells you), add
`"topicScope": ["C", "D.structure"]` to the mapping or to that paper
(`C` = the whole topic, `D.structure` = one key point; missing or `[]` =
all topics). See "Scope" below.

### Tagging

The same rules the worksheet editor gives its AI. Tag what the item
**TESTS: what a student must know or do to earn the marks, not words that
merely appear in the text.** A line "C.ped#arc" is a point inside the key
point "C.ped". Use only codes from the list. Prefer a point code; use a key-point code only when no single point inside it fits.

For each item, one pick per syllabus code:
- "code": a code from LIST.
- "weight": "main" for the one code the unit mostly tests (exactly one per unit), "also" for at most two more that the marks also need.
- "band": "know" (recall, state, define, identify), "apply" (calculate, explain, analyse, compare, draw or use a diagram) or "evaluate" (discuss, assess, judge, recommend, "do you agree").
- "conf": "high" when the unit cannot be answered without this code; "medium" when it fits but another could; "low" for a guess.
- "why": one short sentence in the paper's language saying what the unit asks for.
- "outside" (on the item, optional): when earning the marks needs something EXCLUDED lists as not required, name it in a few words; otherwise "".
Give every unit at least one item. Do not tag a unit that has no words.

Marks are split among an item's picks, main 2 : also 1. Easy to confuse:
- price ceiling / floor, minimum wage → `C.intervention#price`; quota →
  `C.intervention#quota`; unit tax / subsidy and who bears it →
  `C.intervention#tax-subsidy` (add `C.ped#factors` only if elasticity
  decides the answer); the deadweight loss they cause →
  `E.efficiency#deviations`.
- consumer / producer surplus as such → `C.surplus#…`; total social
  surplus, MB = MC → `E.efficiency#conditions`.
- external costs / benefits and market vs government solutions →
  `E.efficiency#externalities`; Lorenz curve, Gini → `E.equity#measuring`.
- substitutes, complements, superior / inferior goods →
  `C.individual-demand#related-goods`; "change in quantity demanded vs
  change in demand" → `C.individual-demand#qd-vs-demand`.
- GDP and its approaches → `F.national-income#gdp`; welfare and
  international comparison → `F.national-income#uses-limits`; CPI /
  deflator → `F.price-level#whole`; unemployment rate →
  `F.unemployment#whole` but the meaning and cost of unemployment →
  `I.unemployment#…`.
- AD-AS shifts and their effect on output and price level →
  `G.equilibrium#changes`; AD components → `G.ad#determinants`.
- Linked Exchange Rate → `J.exchange-rate#linked-rate`; HKMA's central
  banking → `H.banks#hk-central-banking`; banking multiplier →
  `H.money-supply#credit-creation`.
- comparative advantage, gains from trade → `J.trade#advantage`; tariffs,
  quotas on imports → `J.trade#barriers`.
- Data-response and essay parts: tag each part separately.

### Scope (`--scope`)

| You write | Means |
|---|---|
| `auto` (default) | the Compulsory Part + the Elective Part with more marks (as the editor) |
| `EL1` / `EL2` | the Compulsory Part + that Elective Part |
| `compulsory` / `all` | the Compulsory Part only / everything, both electives |
| `A-E` · `C,D,E` | these topics only |
| `compulsory,-J` | the Compulsory Part without J |
| `C.ped,C.pes` | these key points only |

Topics outside the scope that the paper still tests show as "not counted".

**The paper's own topics (`topicScope`).** A mapping (or one paper in
it) may carry the topics the paper is meant to cover, as the Econ
Worksheet editor stores them: `"topicScope": ["A", "B", "C.ped"]` (a
letter = the whole topic, `C.ped` = that key point; `"scope": [...]` is
read the same). Missing, `[]` or every topic = the default above. The
counts and gaps are then made only within those topics, the report says
"Counted within this paper's topics: A, B, C (1/11)", and lists the
questions whose main pick falls outside them. For a set, every paper's
topics count together; a paper without any makes it all topics. **If
both are given, `--scope` wins** (the script prints a warning).

### What the report counts

Key points tested (of the key points in scope), lesson hours touched (each
topic's suggested hours, guide p. 23, spread over its key points by their
points), points tested, and marks analysed; per topic and key point the
marks by Know / Apply / Evaluate, % of marks, % of hours and the questions;
the gaps (key points no question tests); and every item's picks. For a
mock set: the whole set, then each paper.

### If you cannot run code

Tag the items in your head with the list below and count by hand: key
points tested ÷ key points in scope (49 for the Compulsory Part, 51 with
one Elective Part). Reply with the same summary (key points tested, the
gaps by topic) and a table per topic. Say in one line that the PDF needs
a code tool.

If the script prints `NO CHINESE FONT`, it writes an `.html` report
instead: send that and say "open it and print to PDF".

## The syllabus

HKDSE Economics, Curriculum and Assessment Guide (2025): the Compulsory
Part A–J and Elective Parts 1 and 2. LIST and EXCLUDED below are the
editor's, word for word. Always use these codes; the script refuses
anything else.

<!-- BEGIN SYLLABUS -->
LIST

```
# A Basic Economic Concepts
A.social-science  Economics as a social science
A.social-science#whole  Economics as a social science (the whole key point)
A.scarcity  Scarcity, choice and opportunity cost
A.scarcity#scarcity  Scarcity, choice and opportunity cost · The source of economic problems: scarcity
A.scarcity#choice-cost  Scarcity, choice and opportunity cost · Choice and opportunity cost
A.basic-problems  The three basic economic problems
A.basic-problems#three-questions  The three basic economic problems · What to produce? How to produce? For whom to produce?
A.basic-problems#how-society  The three basic economic problems · How society tackles the basic economic problems
A.basic-problems#property-rights  The three basic economic problems · Private property rights and its importance in a market economy
A.specialization  Specialization and exchange
A.specialization#whole  Specialization and exchange (the whole key point)
A.circular-flow  Circular flow of economic activities
A.circular-flow#households-firms  Circular flow of economic activities · Consumption of households and production of firms
A.circular-flow#production-income-expenditure  Circular flow of economic activities · The relationship among production, income and expenditure
A.positive-normative  Positive and normative statements
A.positive-normative#whole  Positive and normative statements (the whole key point)
# B Firms and Production
B.ownership  Ownership of firms
B.ownership#forms  Ownership of firms · Forms of ownership
B.ownership#liability  Ownership of firms · Limited and unlimited liability
B.ownership#shares-bonds  Ownership of firms · Shares and bonds as sources of capital
B.production-types  Types/stages of production
B.production-types#whole  Types/stages of production (the whole key point)
B.goods  Types of goods and services produced
B.goods#producer-consumer  Types of goods and services produced · Producer and consumer goods
B.goods#private-public  Types of goods and services produced · Private and public goods
B.division-of-labour  Division of labour
B.division-of-labour#types  Division of labour · Types: simple, complex and regional
B.division-of-labour#pros-cons  Division of labour · Advantages and disadvantages
B.division-of-labour#limitations  Division of labour · Limitations
B.factors  Factors of production
B.factors#human  Factors of production · Human resources
B.factors#natural  Factors of production · Natural resources
B.factors#man-made  Factors of production · Man-made resources
B.factors#hk-features  Factors of production · The features of (i) to (iii) in Hong Kong
B.costs  Production and costs in the short run and long run
B.costs#short-long-run  Production and costs in the short run and long run · Definition of short run and long run
B.costs#diminishing-returns  Production and costs in the short run and long run · Law of diminishing marginal returns
B.costs#costs  Production and costs in the short run and long run · Cost of production
B.costs#scale  Production and costs in the short run and long run · Economies and diseconomies of scale
B.costs#integration  Production and costs in the short run and long run · Expansion and integration of firms
B.objectives  The objectives of firms
B.objectives#profit-max  The objectives of firms · Profit maximization with given prices and marginal cost schedule
B.objectives#other-objectives  The objectives of firms · Other objectives: market share, provision of non-profit making services, corporate social responsibility, etc
# C Market and Price
C.law-of-demand  Law of Demand
C.law-of-demand#whole  Law of Demand (the whole key point)
C.individual-demand  Individual demand
C.individual-demand#factors  Individual demand · Factors affecting individual demand
C.individual-demand#related-goods  Individual demand · Complements and substitutes, superior and inferior goods
C.individual-demand#schedule-cp  Individual demand · Individual demand schedule and importance of the ceteris paribus assumption
C.individual-demand#qd-vs-demand  Individual demand · Difference between change in quantity demanded and change in demand
C.market-demand  Market demand
C.market-demand#summation  Market demand · Horizontal summation of individual demand curves
C.market-demand#factors  Market demand · Factors affecting market demand
C.individual-supply  Individual supply
C.individual-supply#factors  Individual supply · Factors affecting individual supply
C.individual-supply#schedule-cp  Individual supply · Individual supply schedule and importance of the ceteris paribus assumption
C.individual-supply#qs-vs-supply  Individual supply · Difference between change in quantity supplied and change in supply
C.market-supply  Market supply
C.market-supply#summation  Market supply · Horizontal summation of individual supply curves
C.market-supply#factors  Market supply · Factors affecting market supply
C.equilibrium  Interaction between demand, supply and price
C.equilibrium#definition  Interaction between demand, supply and price · Definition of equilibrium: no tendency to change
C.equilibrium#price-quantity  Interaction between demand, supply and price · Equilibrium price and quantity
C.equilibrium#shifts  Interaction between demand, supply and price · Effects of change in demand and/or change in supply on equilibrium price and quantity
C.surplus  Consumer and producer surplus
C.surplus#consumer  Consumer and producer surplus · Marginal benefit to consumers, willingness to pay, consumer surplus, demand curve and their relationship
C.surplus#producer  Consumer and producer surplus · Marginal cost of firms, minimum supply-price, producer surplus, supply curve and their relationship
C.surplus#diagram  Consumer and producer surplus · Illustrate consumer surplus and producer surplus in a demand-supply diagram
C.price-functions  Functions of prices
C.price-functions#rationing  Functions of prices · Rationing function: existing supplies are distributed to users with highest value
C.price-functions#allocative  Functions of prices · Allocative function:
C.ped  Price elasticity of demand
C.ped#arc  Price elasticity of demand · Arc elasticity
C.ped#revenue  Price elasticity of demand · Relationship between price elasticity and total revenue
C.ped#factors  Price elasticity of demand · Factors affecting price elasticity of demand
C.pes  Price elasticity of supply
C.pes#arc  Price elasticity of supply · Arc elasticity
C.pes#factors  Price elasticity of supply · Factors affecting price elasticity of supply
C.intervention  Market intervention
C.intervention#price  Market intervention · Price intervention: price ceiling and price floor
C.intervention#quota  Market intervention · Quantity intervention: quota
C.intervention#tax-subsidy  Market intervention · Unit tax and unit subsidy
# D Competition and Market Structure
D.structure  Perfect competition and imperfect competition (monopolistic competition, oligopoly and monopoly)
D.structure#market  Perfect competition and imperfect competition (monopolistic competition, oligopoly and monopoly) · Definition of market
D.structure#features  Perfect competition and imperfect competition (monopolistic competition, oligopoly and monopoly) · General features
D.structure#monopoly-power  Perfect competition and imperfect competition (monopolistic competition, oligopoly and monopoly) · Sources of monopoly power
# E Efficiency, Equity and the Role of Government
E.efficiency  Efficiency
E.efficiency#conditions  Efficiency · Conditions for efficiency: Maximization of total social surplus; marginal benefit equals marginal cost
E.efficiency#deviations  Efficiency · Deviations from efficiency:
E.efficiency#externalities  Efficiency · Divergence between private and social costs (benefits): market versus government solutions, illustrated by examples ONLY
E.equity  Equity
E.equity#efficiency-equity  Equity · Efficiency and equity in a market economy
E.equity#measuring  Equity · Measuring income inequality: income distribution, Lorenz curve and Gini coefficient
E.equity#sources  Equity · Sources of income inequality: human capital (e.g. skill differentials), discrimination and unequal ownership of capital, etc
E.policy  Policy concerns
E.policy#aims  Policy concerns · Equalizing income or equalizing opportunities
E.policy#disincentives  Policy concerns · Disincentive effects of taxes and transfers
E.policy#trade-off  Policy concerns · Trade-off between equity and efficiency
# F Measurement of Economic Performance
F.national-income  National income
F.national-income#general-term  National income · National income as a general term for aggregates like Gross Domestic Product (GDP) and Gross National Income (GNI)
F.national-income#gdp  National income · Gross Domestic Product (GDP)
F.national-income#gni  National income · GNI as GDP plus net income from abroad
F.national-income#uses-limits  National income · Uses and limitations of national income statistics as an indicator of economic welfare and for international comparison
F.price-level  General price level as measured by Consumer Price Index and implicit price deflator of GDP
F.price-level#whole  General price level as measured by Consumer Price Index and implicit price deflator of GDP (the whole key point)
F.unemployment  Unemployment and underemployment rates as measured in terms of the percentage of unemployed and underemployed persons in the labour force
F.unemployment#whole  Unemployment and underemployment rates as measured in terms of the percentage of unemployed and underemployed persons in the labour force (the whole key point)
F.hk-trends  Recent trends of national income, general price level and unemployment in Hong Kong
F.hk-trends#whole  Recent trends of national income, general price level and unemployment in Hong Kong (the whole key point)
# G National Income Determination and Price Level
G.ad  Aggregate demand (AD)
G.ad#slope  Aggregate demand (AD) · Reasons for a downward sloping AD curve
G.ad#determinants  Aggregate demand (AD) · Determinants of aggregate demand:
G.as  Aggregate supply (AS)
G.as#sras  Aggregate supply (AS) · Reason for an upward sloping short run AS curve
G.as#lras  Aggregate supply (AS) · Reasons for a vertical long run AS curve
G.as#factors  Aggregate supply (AS) · Factors affecting short run and long run AS
G.equilibrium  The determination of level of output and price
G.equilibrium#equilibrium  The determination of level of output and price · Determination of the equilibrium level of output and price level in the AS-AD model
G.equilibrium#changes  The determination of level of output and price · Changes in the equilibrium level of output and price level caused by change(s) in the AD and/or AS
G.equilibrium#employment-output  The determination of level of output and price · Relationship between employment and output level
# H Money and Banking
H.money  Money
H.money#definition  Money · Definition of money
H.money#functions  Money · Nature and functions of money
H.banks  Banks: functions and services
H.banks#commercial-central  Banks: functions and services · Commercial banks and central bank
H.banks#hk-tiers  Banks: functions and services · Licensed banks, restricted licence banks and deposit-taking companies in Hong Kong
H.banks#hk-central-banking  Banks: functions and services · How central banking functions are performed in Hong Kong
H.money-supply  Money supply
H.money-supply#definitions  Money supply · Definitions of money supply in Hong Kong
H.money-supply#credit-creation  Money supply · Credit creation/contraction and the banking multiplier
H.money-demand  Money demand
H.money-demand#motives  Money demand · Meaning of transactions demand for money and asset demand for money
H.money-demand#interest-income  Money demand · Money demand as a function of nominal interest rate and income
H.interest  Determination of interest rate in the money market
H.interest#whole  Determination of interest rate in the money market (the whole key point)
H.financial-centre  Hong Kong as a financial centre
H.financial-centre#factors  Hong Kong as a financial centre · Factors contributing to its development as a financial centre
H.financial-centre#effects  Hong Kong as a financial centre · Effects on the Hong Kong economy
# I Macroeconomic Problems and Policies
I.cycles  Business cycles: a description of the short run fluctuations in real GDP around the long run trend
I.cycles#whole  Business cycles: a description of the short run fluctuations in real GDP around the long run trend (the whole key point)
I.inflation  Inflation and deflation
I.inflation#definitions  Inflation and deflation · Definitions of inflation and deflation
I.inflation#real-interest  Inflation and deflation · Relationship between nominal and real interest rates
I.inflation#redistribution  Inflation and deflation · Redistributive effects
I.inflation#quantity-theory  Inflation and deflation · Inflation and Quantity Theory of Money
I.unemployment  Unemployment
I.unemployment#meaning  Unemployment · Meaning of unemployment
I.unemployment#underemployment  Unemployment · Meaning of underemployment
I.unemployment#cost  Unemployment · Cost of unemployment
I.fiscal  Fiscal policy
I.fiscal#meaning  Fiscal policy · Meaning of fiscal policy
I.fiscal#effects  Fiscal policy · Effect of fiscal policy on the level of output and price
I.monetary  Monetary policy
I.monetary#meaning  Monetary policy · Meaning of monetary policy
I.monetary#effects  Monetary policy · Effect of monetary policy on the level of output and price
# J International Trade and Finance
J.trade  Free trade and trade barriers
J.trade#advantage  Free trade and trade barriers · Absolute advantage, comparative advantage and gains from trade
J.trade#hk-pattern  Free trade and trade barriers · Using the pattern of trade in Hong Kong to illustrate the principle of comparative advantage
J.trade#hk-importance  Free trade and trade barriers · Importance of trade to Hong Kong's economy
J.trade#barriers  Free trade and trade barriers · Trade barriers
J.trade#hk-response  Free trade and trade barriers · Hong Kong's attempts to overcome trade barriers
J.bop  Brief introduction to the balance of payments account
J.bop#current-account  Brief introduction to the balance of payments account · Current account
J.bop#capital-financial  Brief introduction to the balance of payments account · Capital account and financial account
J.exchange-rate  Exchange rate
J.exchange-rate#meaning  Exchange rate · Meaning of exchange rate
J.exchange-rate#price-effects  Exchange rate · Effect of a change in the exchange rate on import price and export price
J.exchange-rate#linked-rate  Exchange rate · Brief introduction to the linked exchange rate system in Hong Kong
# EL1 Monopoly Pricing, Anti-competitive Behaviours and Competition Policy (Elective Part 1, optional)
EL1.pricing  Monopoly Pricing
EL1.pricing#simple-monopoly  Monopoly Pricing · Simple monopoly pricing
EL1.pricing#price-discrimination  Monopoly Pricing · Price discrimination
EL1.competition-policy  Anti-competitive Behaviours and Competition Policy
EL1.competition-policy#forms  Anti-competitive Behaviours and Competition Policy · Major forms of anti-competitive practices
EL1.competition-policy#impact  Anti-competitive Behaviours and Competition Policy · The impact of anti-competitive practices
EL1.competition-policy#ordinance  Anti-competitive Behaviours and Competition Policy · The Competition Ordinance in Hong Kong
# EL2 Extension of Trade Theory, Economic Growth and Development (Elective Part 2, optional)
EL2.trade-theory  Extension of Trade Theory
EL2.trade-theory#ppf  Extension of Trade Theory · Illustration of comparative costs and gains from trade with the aid of production possibilities frontier
EL2.trade-theory#globalization  Extension of Trade Theory · Comparative advantage and its relation to globalization
EL2.growth  Economic Growth and Development
EL2.growth#measurement  Economic Growth and Development · Measurement of economic growth and development
EL2.growth#factors  Economic Growth and Development · Factors affecting growth of an economy
EL2.growth#desirability-costs  Economic Growth and Development · The desirability and costs of economic growth
EL2.growth#comparison  Economic Growth and Development · International/regional comparison
```

EXCLUDED (the guide says these are NOT required)

```
A.social-science: the methodology (scientific method) of economics
A.scarcity: present-value calculation
A.basic-problems: theories on types of economic systems (illustration by examples only)
B.ownership: classification of partnership; classification of shares and bonds; documents for setting up a business
B.goods: modelling of public goods; impure public goods
B.costs: general relationship between total, marginal and average cost curves; relationship between short-run and long-run cost curves; link between diminishing returns and the U-shaped marginal cost curve; further classification of internal / external economies of scale; methods of integration such as takeover and merger
B.objectives: long-run supply; shut-down point and break-even point; graphical relationship between MC, AC, AVC and the supply curve; a monopolist has no supply curve
C.law-of-demand: the term "Alchian's Generalisation"
C.individual-demand: Giffen goods
C.surplus: utility, marginal rate of substitution and indifference curves; methods of extracting consumer surplus; the term "marginal use value"
C.price-functions: graphical analysis
C.ped: point elasticity, cross elasticity and income elasticity; the second law of demand
C.pes: point elasticity and cross elasticity
D.structure: general analysis with marginal revenue and marginal cost curves
E.efficiency: the term "Pareto condition"; the claim that it is always efficient when all constraints are considered; the Coase theorem; graphical analysis of divergence beyond consumer / producer surplus diagrams
E.equity: philosophical exploration of equity; efficiency of public goods; efficiency implications of monopoly (Compulsory Part); construction of the Lorenz curve and Gini coefficient; detailed labour-market analysis such as marginal revenue product
E.policy: theoretical discussion of the equity-efficiency trade-off
F.national-income: components of GDP under the income approach; the identity S - I = NX; other GDP measures such as NDP; other GNI measures (constant prices, factor cost, NNI); the Human Development Index (Compulsory Part); how the Census and Statistics Department compiles chain volume measures
F.price-level: construction of the CPI and the implicit price deflator of GDP
F.unemployment: the technical definitions used to compile the statistics
G.ad: derivation of the AD curve; the magnitude of an AD shift; factors affecting the slope of the AD curve; mathematical functions of consumption, investment and net export
G.as: explanation by the Phillips curve; the magnitude of an AS shift; any explanation of an upward-sloping SRAS other than imperfect adjustment of input and output prices
G.equilibrium: the Quantity Theory of Money in this topic; describing the adjustment process between equilibria; an endogenous interest rate (it is treated as exogenous)
H.money-supply: manipulating the cash-deposit ratio in credit-creation calculations
H.interest: alternative models of interest-rate determination such as loanable funds
I.cycles: theories of business cycles
I.inflation: a non-constant velocity of circulation (it is assumed constant)
I.unemployment: the Phillips curve; models or theories of unemployment such as search theory
J.trade: illustrating comparative advantage with the production possibilities frontier (Compulsory Part); effects of tariff and quota on consumer surplus, producer surplus, total social surplus and deadweight loss
J.bop: sub-classification of the current-account components; sub-classification of the capital and financial accounts; telling whether a transaction hits the capital or the financial account
J.exchange-rate: graphical analysis of exchange rates; the mechanism that maintains the linked rate
EL1.pricing: price and output determination under price discrimination; how monopoly profit changes when curves shift; efficiency implications of price discrimination
EL1.competition-policy: graphical analysis of anti-competitive practices
EL2.trade-theory: indifference curves; determining the consumption point by indifference curves
EL2.growth: the aggregate production function; theories and models of economic growth
```
<!-- END SYLLABUS -->

## Privacy

Papers are the teacher's own work. Keep them in the chat or on the
user's computer: never upload them anywhere else.
