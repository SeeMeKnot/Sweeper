# Minesweeper Learning System - Quick Reference

**One-page overview for developers**

---

## Architecture at a Glance

```
VISION LAYER → LEARNING LAYER → DECISION LAYER → OUTPUT
    ↓              ↓                 ↓            ↓
 Screen      Pattern Engine     Hybrid Solver   Move
 Capture  →  Constraint Learn → (Learn+Hard) → Suggestion
 Tile        Probability        coded)
 Classify    Refinement
```

---

## Key Files

| File | Purpose | Lines | Priority |
|------|---------|-------|----------|
| `learning/knowledge_base.py` | Storage | 300 | Critical |
| `learning/pattern_engine.py` | Pattern recognition | 500 | High |
| `learning/constraint_engine.py` | Constraint learning | 400 | High |
| `learning/probability_engine.py` | Probability refinement | 450 | Medium |
| `solver/learning_solver.py` | Integration | 350 | Critical |
| `unified_training_tool.py` (mod) | Data capture | +200 | Critical |

---

## Data Schema v2.0 (Simplified)

```json
{
  "schema_version": "2.0",
  "session_metadata": { "timestamp": "", "grid_size": {} },
  "legacy_color_training": { /* RGB data */ },
  "board_snapshots": [
    {
      "board_state": { "tiles": [...] },
      "action_taken": { "target_tile": {}, "was_safe": true },
      "constraints_active": [...],
      "patterns_detected": [...]
    }
  ],
  "pattern_annotations": [...],
  "outcome_data": { "game_result": "won" }
}
```

---

## API Quick Reference

### Knowledge Base
```python
kb = KnowledgeBase("learning_data/")
kb.load_from_disk()
kb.add_pattern(pattern)
kb.save_to_disk()
```

### Pattern Engine
```python
engine = PatternRecognitionEngine(kb)
matches = engine.match_known_patterns(board_state)
engine.learn_new_pattern(pattern, outcome)
```

### Learning Solver
```python
solver = LearningSolver(use_learning=True)
probabilities = solver.calculate_probabilities(board)
analysis = solver.get_detailed_analysis(board)
```

---

## Implementation Phases

### Phase 1: Foundation (Week 1)
- [ ] Schema v2.0
- [ ] KnowledgeBase class
- [ ] Compatibility layer
- [ ] Basic pattern recognition

### Phase 2: Data Capture (Week 2)
- [ ] Enhanced training tool
- [ ] Board state capture
- [ ] Constraint extraction
- [ ] Ground truth comparison

### Phase 3: Pattern Learning (Week 3)
- [ ] Full pattern engine
- [ ] Pattern matching
- [ ] Pattern learning
- [ ] Pattern catalog

### Phase 4: Constraint Learning (Week 4)
- [ ] Constraint engine
- [ ] Weight learning
- [ ] Relationship analysis
- [ ] Prediction improvements

### Phase 5: Probability Refinement (Week 5)
- [ ] Refinement engine
- [ ] Bayesian model
- [ ] Confidence scoring
- [ ] Historical analysis

### Phase 6: Integration (Week 6)
- [ ] LearningSolver
- [ ] Hybrid system
- [ ] Fallback logic
- [ ] Integration tests

---

## Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| Pattern matching | <10ms | Per board |
| Probability calc | <50ms | Total overhead |
| Memory usage | <20MB | In-memory KB |
| Accuracy improvement | +10-15% | vs baseline |
| Learning speed | 50 sessions | To good performance |

---

## Common Patterns to Recognize

1. **1-2-1** (Horizontal/Vertical)
   - Three numbers: 1, 2, 1
   - Edge tiles safe, center tile mine

2. **1-1** (Corner)
   - Two adjacent 1s
   - Shared neighbors safe

3. **1-2-2-1** (Line)
   - Four numbers in sequence
   - Complex deduction

4. **2x2 Box**
   - Four numbers forming square
   - Multiple constraints overlap

---

## Integration Points

### Existing Code (Keep)
- `solver/probability_solver.py` - Base logic
- `vision/tile_classifier.py` - Vision
- `unified_training_tool.py` - Color training

### New Code (Add)
- `learning/` - All learning modules
- `learning_data/` - Learned knowledge
- `solver/learning_solver.py` - Hybrid solver

### Modified Code (Enhance)
- `solver/probability_solver.py` - Add hooks
- `unified_training_tool.py` - Add capture
- `utils/training_data_loader.py` - Schema v2

---

## Testing Strategy

```python
# Unit test each module
pytest tests/test_pattern_engine.py
pytest tests/test_constraint_engine.py
pytest tests/test_probability_engine.py

# Integration test
pytest tests/test_learning_integration.py

# Performance test
pytest tests/test_performance.py --benchmark

# Accuracy test
pytest tests/test_accuracy.py --with-ground-truth
```

---

## Fallback Strategy

```
Try Learning → Success? → Use
      ↓
   Failure
      ↓
Log Warning
      ↓
Use Hardcoded Solver
      ↓
Return Result
```

**Never fail completely - always have working solution**

---

## Key Design Principles

1. **Augment, Don't Replace**: Learning enhances hardcoded logic
2. **Graceful Degradation**: Always fall back to working solution
3. **Incremental Improvement**: Gets better with more data
4. **Low Friction**: Easy to capture training data
5. **Backward Compatible**: Existing functionality preserved

---

## Quick Start Commands

```bash
# Create directory structure
mkdir learning learning_data learning_data/archives

# Initialize knowledge base
python -c "from learning.knowledge_base import KnowledgeBase; kb = KnowledgeBase(); kb.save_to_disk()"

# Run training tool with learning mode
python unified_training_tool.py

# Test pattern recognition
pytest tests/test_pattern_engine.py -v

# Benchmark performance
python -m cProfile -o learning.prof solver/learning_solver.py
```

---

## Debugging Tips

### Learning Not Working?
1. Check if knowledge base loaded: `kb.get_summary()`
2. Verify patterns exist: `len(kb.patterns) > 0`
3. Check learning enabled: `solver.use_learning == True`
4. Review logs: Look for fallback warnings

### Poor Accuracy?
1. Need more training data (50+ sessions)
2. Check pattern confidence scores
3. Verify ground truth correctness
4. Review constraint weights

### Performance Issues?
1. Profile with cProfile
2. Check pattern cache hit rate
3. Reduce knowledge base size (prune)
4. Use lazy loading

---

## Resources

- **Full Architecture**: `LEARNING_ARCHITECTURE.md`
- **Implementation Guide**: `LEARNING_IMPLEMENTATION_GUIDE.md`
- **API Documentation**: `learning/API.md` (after Phase 7)
- **Pattern Catalog**: `learning/PATTERNS.md` (after Phase 3)

---

## Contact

Questions about the learning system?
- Read full architecture document first
- Check implementation guide for code templates
- Review test files for usage examples
- Consult API documentation for details

---

**Version**: 1.0 | **Last Updated**: 2025-10-14 | **Status**: Design Complete
