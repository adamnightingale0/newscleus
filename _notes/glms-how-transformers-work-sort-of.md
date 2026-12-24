---
title: "gLMs - How Transformers Work (Sort Of)"
kind: "notes"
date: 2026-12-03
notion_id: "42b55436-70d7-805c-ae60-fb98297113d6"
---
{% raw %}
<i>Note: This document is made for my own understanding, and is a rough draft. There may be current inaccuracies - I haven’t fully understood/fact-checked everything yet. Do not use this as a source of information for anything important   - Adam </i>

## Transformer Architecture

### Context

The biological “meaning” of a nucleotide/string of nucleotides is dependent on the sequence context - the surrounding nucleotides (both proximal and distant). In natural language, we can look at this example

<i>“To see why it was invented, consider the word </i><i><b>"bank"</b></i><i> in two sentences:</i>

- <i>"I sat by the river </i><i><b>bank</b></i><i>."</i>
- <i>"I went to the </i><i><b>bank</b></i><i> for a loan."</i>

<i>The word is identical, so its meaning depends entirely on </i><i><b>context</b></i><i>.”</i>

Older AI models used for understanding DNA/RNA sequences read sequences one chunk at a time in a linear fashion, which limited their ability to capture sequence context over a long sequence. The transformer architecture skips that bottleneck by reading the whole sequence at once.

## How a transformer architecture works step-by-step

## Step 1 - Tokens & embeddings

Computers do not read text. They perform mathematical calculations. Before gLMs can do anything with sequencing data, they need to represent it numerically via <b>tokenisation and embedding</b>

<h3 markdown="span">
Tokenisation 
</h3>

Tokenisation is the process of breaking a sequence into discrete chunks for prediction. As DNA/RNA sequences don’t have natural words like in English, the tokeniser used is one of the biggest design choices in gLMs.

A tokeniser takes a string of nucleotides and maps it to a sequence of integer IDs from a fixed vocabulary. This vocabulary also includes special control tokens like &#91;MASK&#93; for hidden bases or &#91;PAD&#93; to make sequences the same length. There are 3 main techniques for tokenisation used in gLMs:

<ol>
<li markdown="1">
Single-nucleotide tokenisation: each nucleotide (ACTG) is represented by its own token. 

Vocabulary = &#123;A, C, T, G, + special tokens&#125;, with each nt represented by an integer (e.g., A = 1, C = 2…)

This method gives single-base resolution for prediction, useful for variant effect prediction, but provides no sequence compression. A standard Transformer’s compute requirements scales quadratically with sequence length (N\^2), meaning character-level tokenisation is rarely used in pure transformers. However, long-context architectures with with better compression can use it (HyenaDNA, Mamba, Caduceus)
</li>
<li markdown="1">
k-mer tokenisation

DNA is chopped into fixed length k-mers of consecutive nucleotides (usually k = 6, gives 4096 tokens). k-mer tokenisation can be <b>overlapping </b>(slides window one base at a time) or <b>non-overlapping </b>(cuts sequence into discrete k-length chunks).

<p markdown="span">
Overlapping is useful for capturing more sequence detail and is more robust to indels in sequences (as not effected by the reading frame) but it is computationally expensive. Overlapping provides nearly no compression, because the number of tokens is given by:

Tokens = $$L- k +1$$
</p>

Where L is length of sequence and k is token length

This makes overlapping less favoured than non-overlapping for large sequences. The problem with non-overlapping is that a single indel can shift a sequence’s reading frame, making the tokenisation method less robust

<figure><img src="/assets/img/notes/42b5543670d7805cae60fb98297113d6/866c77ed43f8b422.png" alt="From Gemini" loading="lazy"><figcaption markdown="span">From Gemini</figcaption></figure>
</li>
<li markdown="1">
Byte-pair encoding (BPE)

BPE starts with just the nucleotides &#123;A, C, T, G&#125; and then scans a massive genome dataset to find the most frequent adjacent pair of symbols (e.g., &#123;AT&#125;) and saves it as a token. This search-and-merge approach repeats until a token vocabulary of a desired size is constructed. BPE is most commonly used of these 3 methods because it can compress sequences by 4-5x while not suffering overlapping leakage and remaining more robust to indels
</li>
</ol>

## Embedding

### Embedding matrix

Whichever tokenisation method is used, the outcome is a token vocabulary representing <i>x</i> tokens each with a specific ID. This ID is then used in an embedding process, which converts each ID into a list of numbers (a ‘vector’) that the neural network can actually do maths on.

To do this, the model has an <b>embedding matrix</b> which functions as a look-up table. For a vocabulary of 4096 tokens, the model uses an <b>embedding dimension of 768</b> meaning the matrix has 4096 rows x 768 columns.

1 row per token; 768 numerical values per row (the ‘vector’). At the start of model training, the embedding matrix is filled with random numbers, but during training runs, these values are modified as the model predicts masked tokens based on surrounding tokens in the training data. Over time, tokens that appear in similar biological contexts drift towards the same embedding space as each other.

Example: If the token ‘ACTGTG’ and ‘CCCTGA’ were both frequently found in similar promoter regions of a genome, their vectors would end up being similar lists of numerical values, even though their nucleotide sequences have little surface-level similarity.

### Positional encoding

One of the strengths of a transformer is that it processes tokens in parallel. However, that means there's no information about the tokens' positions within the sequence in the embedding vectors by themselves. To enable the model to restore sequence order and analyse token context with sequence order, there are two approaches

1. Absolute positional embedding
   <p markdown="span">
   A separate vector representing position one, position two, position three is added directly to each token's embedding before it enters the network. This limits the model if the sequence is longer than the maximum position it saw during training
   </p>
2. Relative position methods
   <p markdown="span">
   Instead of stamping fixed positions onto embeddings at the start, modern models inject the relative distance between tokens directly inside the attention step. This lets models generalise much better to longer genomic sequences
   </p>

<figure><img src="/assets/img/notes/42b5543670d7805cae60fb98297113d6/0b91dff336612426.png" alt="From Gemini" loading="lazy"><figcaption markdown="span">From Gemini</figcaption></figure>

## Step 2: Self-attention computation

Self-attention is the step that makes a Transformer a Transformer. After step one, the model has broken the sequence into a bunch of different tokens, each with a positional embedding. That means the final representation of the sequence is a vocabulary of vectors, each with positional information encoded

Self-attention is the mechanism by which we understand context. In biological sequences, the meaning of a given token depends on the other tokens around it. For example, the biological function of promoter regions might depend on the presence of enhancer sequences located thousands of base pairs away. Self-attention lets every token inspect every other token across the entire sequence and ask, how relevant are you to me?

To compute this relevance, the transformer uses a concept borrowed from database search engines: query, key, value

Query (Q) is what you are looking for<br />Key (K) is the labels or titles of all possible items in the system<br />Value (V) is the actual content of each item

<p markdown="span">
In self-attention, every single token acts as a query, a key, and a value at the same time. Before training, the model doesn't know anything about the Q, K, or, V values in the token vectors, they are just represented by random noise. The biological roles of the tokens aren't programmed in. They emerge after training. 
</p>

#### Weight matrix relationship scoring

To determine the query, key or value for a given token, the model uses three different weight matrices together with the token's vector. The model has 3 learned weight matrices WQ, WK, WV. Multiplying each token’s embedding vector by these matrices allows it to be converted into 3 specialised vectors:

$$Embedding \times W_Q = Q$$

$$Embedding \times W_K = K$$

$$Embedding \times W_V = V$$

To then compare tokens against each other, the Transformer multiplies matching Query and Key values to obtain a dot product. For example, to find out how much Token A relates to Token B, QA is multiplied against KB to generate a <b>dot product score</b>

$$Score = Q_A \times K_B$$

If the score is high, QA and KB point in a similar direction and have strong relevance to each other. If they point in perpendicular directions, the score is near zero. This process is calculated for every single token in the sequence to produce a list of raw matching scores

#### Scale and Softmax (Attention weights)

<p markdown="span">
The scores for each token (in relation to all other tokens) are divided by a scaling factor to reduce their size, and then run through a Softmax function which turns the raw scores are converted into positive percentages that sum to 100%. These are called the attention weights, and they are calculated for every token. Attention weights for a token are a vector that represents how strongly that token relates to every other token in the sequence, proportionally. Once we've generated the attention weights for a token, the final step is to multiply each attention weight by the value vector of the corresponding token it refers to. For example, if the attention weight for token x is 0.3, that 0.3 will be multiplied by the value vector of token x. 
</p>

The final product is a vector encoding information about the proportionally weighted relationships and values of Token A in relation to all other Tokens blended with the value vectors of all tokens in the sequence. This is calculated simultaneously for all tokens in the sequence.

In many modern transformer architectures, multiple “attention heads” perform the self-attention calculations at the same time. The process as described above uses a single head, but in reality, many architectures split the work across multiple heads and concatenate the resulting sub-vectors into a larger final vector. However, this can create segmentation and disrupt learned relationships between two tokens if they sit in different segments of the concatenated vector. After concatenation, the vector is multiplied by a final weight matrix called the output projection matrix which allows the model to weigh how much to trust Head 1 vs Head 2, and blend the concatenated vector values into one final vector.

NB: As with all of the weight matrices, the numbers inside the output projection matrix (WO) start as random noise and are learned during training.

## Step 3 - Feeding forward

<p markdown="span">
While self-attention lets tokens communicate to gather context, feeding forward is the process by which each token thinks individually about what it learned, stabilises its values, and repeats the cycle dozens of times to build a deeper understanding. Every single transformer consists of multiple layers. Each layer contains one self-attention block followed by a process of addition and normalisation, a feed-forward layer, and a second round of “add and norm”. 
</p>

### Add and norm

Before and after the feed-forward layer, the vectors for each token go through a process of addition and normalisation. this serves several functions, including maintaining model stability and enabling more efficient training.

<p markdown="span">
After the self-attention process, the newly generated vector for Token A is <b>added </b>to the original vector rather than replacing it completely. This allows the model to preserve some of the identity of Token A (e.g., information about the original nucleotide identity and position in the sequence) while adding new context in an iterative fashion. 
</p>

$$
\text{Updated Vector} = x_{\text{original}} + \text{Attention}(x_{\text{original}})
$$

Adding the vectors together is also important for enabling the Transformer to learn via a process called backpropagation. During model training, the model makes an output prediction at the very end and calculates an error score called the <b>Loss (L). </b>To improve the values of its weight matrices it needs to know how much changing values in matrices in layer 1 will change the loss at layer 24.

To calculate this, backpropagation uses the chain rule, which multiplies local derivatives together step by step from the last layer back to the first:

$$
\frac{\partial L}{\partial x_1} = \frac{\partial L}{\partial x_{24}} \cdot \frac{\partial x_{24}}{\partial x_{23}} \cdot \frac{\partial x_{23}}{\partial x_{22}} \cdots \frac{\partial x_2}{\partial x_1}
$$

The problem is that as the number of layers increases, backpropagation leads to each the value of each subsequent derivative either ballooning in size (>1) or tending to zero (&#60;1) which can lead to increasingly erratic changes in weights in earlier layers (>1) or making the loss signal effectively zero by the time it reaches early layers, meaning early layers stop learning.

Adding the original input vector for token A to the output vector for token A from the self-attention layer helps to maintain the strength of the original loss signal at layer 24, ensuring that it reaches earlier layers. To see why, let $$x$$ be the original input vector and $$F(x)$$ be the output vector from the attention layer

<p markdown="span">
$$y = x + F(x)$$    
</p>

This formula represents the summed vector for Token A. If we calculate the derivative of $$y$$ with respect to $$x$$ we get:

$$
\frac{\partial y}{\partial x} = 1 + \frac{\partial F(x)}{\partial x}
$$

<p markdown="span">
 In this formula, the derivative $$\frac{\partial y}{\partial x}$$ represents how much the output $$y$$ changes with regards to the input $$x$$.
</p>

The incoming gradient (the loss signal) from the layers above passes through each layer. When it reaches each layer, the chain rule distributes it across both terms:

$$
\frac{\partial L}{\partial x} = \frac{\partial L}{\partial y} \cdot \left(1 + \frac{\partial F(x)}{\partial x}\right) = \underbrace{\frac{\partial L}{\partial y}}_{\text{Direct effect on layer}} + \underbrace{\frac{\partial L}{\partial y} \cdot \frac{\partial F(x)}{\partial x}}_{\text{Through the sub-layer}}
$$

This creates two paths for the backpropagation of the loss signal: one cascading path that changes value through each sub-layer, and one “direct” path that preserves the value of the incoming loss signal $$\frac{\partial L}{\partial y}$$ through the $$+1$$ term. This ensures that the early layers receive some representation of the loss signal if the derivatives tend to zero.

To prevent weight updates in earlier layers becoming erratic under a compounding increasing loss signal cascade, <b>layer normalisation </b>is used to restrict the magnitude of the numbers inside the vectors of each layer. For each token vector, the vector is normalised in a 3-step process

1. Compute the mean ($$\mu$$) and variance ($$\sigma^2$$) across the 768 numbers inside that single token's vector.
2. Standardize the vector so it has a mean of $$0$$ and a standard deviation of $$1$$:
   $$
\hat{x} = \frac{x - \mu}{\sqrt{\sigma^2 + \epsilon}}
$$

   <p markdown="span">
   (where $$\epsilon$$ is a tiny number like $$10^{-5}$$ just to prevent dividing by zero)
   </p>
3. Apply two small learned parameters—a scale ($$\gamma$$) and a shift ($$\beta$$)—so the network can adjust the range if a specific feature needs it:

$$
\text{LayerNorm}(x) = \gamma \hat{x} + \beta
$$

Layer normalisation is applied during the feed-forward function of a Transformer, and standardises the range of values vectors can have. During backpropagation, the chain rule forces the backpropagating gradient to multiply by the derivative of the LayerNorm, which scales the gradient by &#126;$$\frac{1}{\sigma}$$. If a layer’s values get big, $$\sigma$$ grows. This shrinks large gradients during backpropagation, allowing normalisation to act like a shock-absorber to prevent cascading compounding increases during backpropagation that disrupt the stability of early layer weights.

### The feed-forward network

Once stabilised, each token's vector enters a feedforward network layer. Unlike the self-attention layer, there's no communication between tokens here. The exact same neural network is independently applied to each token in a 3 step process of expansion, activation and compression:

1. Expansion
   <p markdown="span">
   The token’s vector is multiplied by a learned weight matrix ($W_1 $) that increases the size of the vector (e.g., from 768 dimensions to 3072 dimensions). This is done to give the model a large working space (a “hidden layer”) in which it can separate overlapping features. $W_1 $ contains encoded information about the patterns found in the dataset in pre-training, and comparing the token vectors with the matrix allows the model to apply these learned patterns to interpret the context generated by Self-attention
   </p>
2. Non-linear activation
   <p markdown="span">
   Each value in the expanded (3072) vector is independently pushed through an <b>activation curve </b>function. Negative values are pushed towards 0 (switched off) and positive values remain positive (switched on). You can roughly think of this step as converting our range of continuous numbers associated with each token into a constellation of on/off signals, but with on signals of different magnitude
   </p>
3. Compression
   <p markdown="span">
   After the removal of negative values, the expanded vector is multiplied by a second weight matrix $$W_2$$ that compresses it back down to the original vector size (e.g., 768) 
   </p>

The main function of a feed-forward network (FFN) layer is to convert the summed and normalised output vector from the self-attention layer into a cleaner constellation of on/off signals. Relationships between tokens and the patterns from pre-training in the $$W_1$$ matrix produce positive values, with stronger patterns producing higher magnitude positive values. These are preserved in the FFN curve function, while the “noise” (negative values) generated by random non-interacting token relationships is removed by setting them to &#126;0. Finally, the $W_2 $ matrix uses those active matches to pull stored features from the weights and combine them back into a continuous smaller vector ready for the next layer, which is another round of addition and normalisation as previously described.

## Repetition, output and prediction

<p markdown="span">
Everything described up to this point (after tokenisation/embedding) consists of one transformer block within a neural network. In real models, these blocks are stacked on top of each other multiple times, allowing token vectors to be passed through $$N$$ layers, absorbing greater contextual understanding at each layer. However, the final output from this cycle remains a deeply contextualised set of vectors per token, which are not useful in and of themselves. The final step is to apply an output head, which translates those vectors into the specific output that is desired. These output heads are lightweight translation layers that can be swapped out on the top of a transformer. In the context of gLMs, this means that one transformer can be applied to multiple predictions, for example predicting DNA mutations, classifying sequences as promoters, or predicting gene expression. 
</p>

When a final token vector reach the output head, the vector is multiplied by a weight matrix plus a bias vector to generate a list of raw scores known as logits. One score is generated for every outcome you want to predict. For example, if you want to predict the boundary of a promoter at the nucleotide level, the weight matrix maps each token’s vector to 2 logits &#91;Promoter&#93; and &#91;Not promoter&#93;. These scores are then passed through a softmax function, which converts them into positive probabilities that sum to 100%, allowing the model to “choose” the most likely output as the final prediction for that token.

There are a number of different output heads, each with slightly different architectures depending on the desired outcome from the model. However, the key concept to understand is that transformer architectures can be applied to a variety of genomic tasks, as the contextual and semantic understanding is learned and encoded in the model’s weight matrices during pre-training. We have discussed how these weight matrices function briefly as “pattern detectors”, but how do weight matrices actually “learn” the semantic information encoded in genetic sequences?

## Training a transformer

Training a transformer happens in two distinct phases, pre-training and fine-tuning. Both of these stages use the same process of optimisation, with the main distinction between them being the datasets used.

<p markdown="span">
At the start of training, all learnable parameters in the model are initialised randomly. This includes the embedding table, $$W_Q, W_K, W_V, W_O,$$ the feed-forward matrices $$(W_1, W_2)$$, and the pre-training output head. The training process aims to adjust these parameters in an iterative fashion until the model’s predictions align well with the training dataset. 
</p>

There are two main pre-training objectives for gLM transformers, depending on the desired functionality of the model. These are masked language modelling (MLM), and next-token prediction (NTP).

In Masked Language Modelling (MLM), about 15% of the tokens in the pre-training dataset are randomly hidden by a &#91;MASK&#93; token. The transformer then uses the context of the surrounding sequence to try to predict the identity of the missing tokens.

In Next-token Prediction (NTP), the model “reads” a sequence from left-to-right. At each position, the model uses the contextual information of the previous positions to try to predict the next token in the sequence.

The use of MLM is typical for generating Encoder-only architectures, while NTP is usually for Decoder-only architectures. We will discuss the difference between these architectures shortly.

Regardless of the pre-training paradigm, the general pre-training process can be summarised in 4 simple conceptual steps. To prevent GPU memory from being overwhelmed by feeding in all sequences at once, while also preventing excessive noise being generated by feeding in sequences one at a time, the model is fed sequences in batches (e.g., &#126;100 sequences at a time).

1. Forward pass
   <p markdown="span">
   An initial batch of sequences enters the model layers. It is tokenised and embedded, passes through the stacked self-attention and feed-forward network layers (with addition and normalisation) until it reaches the output head. Here, it produces a probability distribution over the entire model vocabulary which describes how likely the model “thinks” each vocabulary token is to match the prediction target token. The model selects a token based on this probability distribution.
   </p>
2. Measuring error
   <p markdown="span">
   A loss function scores how wrong the model prediction was compared to the known “true” value, and generates a loss score (L)
   </p>
3. Backpropagation
   <p markdown="span">
   As discussed earlier, the algorithm uses the chain rule to transmit the loss (L) signal all the way through the model to the embedding table, calculating the gradient for every single value in each weight matrix (the “weights”). Each gradient calculation tells the model, for a given weight, which way the weight should be adjusted to reduce the loss, and by how much. For example, if the gradient for a given weight is calculated as +10, the loss curve slopes up to the right. To decrease the loss (move down the curve), the weight should shift down and to the left - the value of the weight should decrease. Similarly, if a negative gradient is given, the loss curve slopes down to the right, and the weight must do the opposite - it must increase, to decrease the negative slope of the weight. The magnitude of the calculated gradient contains information about the steepness of the curve: a +50 curve is steeper than a +10 curve, meaning the weight must be adjusted (decreased, in this case) by a greater amount. Once the magnitude of the gradient reaches 0, the loss curve is flat and minimum error has been achieved, leading that weight to stop being adjusted.
   </p>
4. Optimisation
   <p markdown="span">
   Once every weight has a gradient attached to it by backpropagation, an optimiser algorithm must use the information stored in the gradients to actually update the weight values as described above. Once the weights are updated, the stored gradients are wiped clean and the next batch of sequences are fed into the model.
   </p>

This process is run for days or weeks, until it generates a general-purpose foundation model. This model has (hopefully) learned the general semantic relationships between the tokens in the dataset (e.g.,  a collection of Eukaryotic genomes). However, to make the model useful for specific biological tasks (e.g., predicting the effect of a DNA mutation on gene expression), the pre-training output head is replaced with a task-specific head. The model is then fine-tuned on a smaller labelled dataset, using the exact same 4-step loop, with some small tweaks to prevent overwriting the information encoded by pre-training. Depending on the amount of labelled data and compute available, researchers may use several fine-tuning strategies, such as:

1. Full fine-tuning
   <p markdown="span">
   All weights within the model are tweaked, including both the new output head and the entire pre-trained transformer backbone. High accuracy, but requires more compute and larger labelled datasets
   </p>
2. Probing
   <p markdown="span">
   The core transformer weights are left as they are, and only the weights in the output head are trained. Fast and cheap with lower accuracy, but depending on the amount of latent knowledge encoded in the transformer block this might not matter
   </p>
3. Parameter-efficient fine-tuning
   <p markdown="span">
   The core transformer weights are not touched, but small “adapter” matrices are inserted and trained alongside the attention weight matrices. This approach usually updates &#60;1% of the parameters in the model while also approaching full fine-tuning performance
   </p>
{% endraw %}
