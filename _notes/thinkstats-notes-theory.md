---
title: "ThinkStats notes (Theory)"
kind: "notes"
date: 2026-12-21
notion_id: "43d55436-70d7-80c2-ae04-d1db38d3a7c2"
---
{% raw %}
## Chapter 1 Exploratory Data Analysis

[1. Exploratory Data Analysis](https://allendowney.github.io/ThinkStats/chap01.html)

Limitations of anecdotal evidence:

- Small number of observations (not statistically significant)
- Selection bias (respondents are often interested by the query)
- Confirmation bias (supporters of a hypothesis more likely to contribute examples that support it and vice versa)
- Inaccuracy (misremembered etc)

Statistical analysis uses different tools to avoid these pitfalls:

- Large scale data collection
- Descriptive stats summarise the data concisely and evaluate different ways to visualise it
- Exploratory data analysis searches for patterns, differences and features relevant to the query. Also identify limitations/inconsistencies
- Estimation of general characteristics of the distribution/dataset
- Hypothesis testing

This textbook uses data from the National Survey of Family Growth (NSFG)

<p markdown="span">
Stats are used to make conclusions about a population using a sample. NSFG is a <b>cross-sectional study</b> (fixed snapshot of population at given point in time), but it has been repeated several times (giving a “stop-motion” view of the population). 
</p>

<b>Representative</b> studies = sample similar to target population. Hard to do in practice

NSFG deliberately oversamples some groups to ensure sample size is large enough for valid conclusions. This has some limitations.

Codebooks contain descriptions of the dataset.

Recodes are variables that are not raw data, but are calculated using raw data. Usually it is a good idea to use recodes when available, unless there is a good reason to process the raw data independently.

<b>Data validation</b>

When data is transported between software environments, errors can be introduced. Similarly, you can make mistakes when trying to interpret a new dataset. Validating datasets early on allows you to save time later and avoid errors.

Data validation can include computing basic statistics and comparing them with published results. The NSFG codebook has summary tables for each variable (e.g., “Outcome” table encodes the outcome of each pregnancy) that can be checked against the dataset after import.

<b>Data cleaning and transformation</b>

Data cleaning is the process of searching for inconsistencies, removing implausible values, and ensuring consistent formatting of the dataset. Transformation is the conversion of values into different forms (e.g. Grams → Kilograms)

<b>Sumamry statistics</b>

A statistic is a number derived from a dataset, usually intended to quantify some aspect of the data (e.g., the mean). In Pandas, a Series object has a count method that returns the number of values while excluding NaN (null) values.

Variance describes the spread of a set of values. It is the mean of the squared deviations (the distance from the mean of each point)

squared&#95;deviations = (values - mean) &#42;&#42; 2

<p markdown="span">
The variance can be calculated 
</p>

var = squared&#95;deviations.sum() / n

Variance is useful in some ways but it isn’t an intuitive descriptive statistic. A better option is <b>standard deviation</b> which is the square root of variance

<b>Interpretation</b>

To use data effectively requires being able to think on two levels: the level of stats and the level of context.

#### Chapter 1 Glossary

The end of each chapter provides a glossary of words that are defined in the chapter.

- <b>anecdotal evidence:</b> Data collected informally from a small number of individual cases, often without systematic sampling.
- <b>cross-sectional study:</b> A study that collects data from a sample of a population at a single point or interval in time.
- <b>cycle:</b> One data-collection interval in a study that collects data at multiple intervals in time.
- <b>population:</b> The entire group of individuals or items that is the subject of a study.
- <b>sample:</b> A subset of a population, often chosen at random.
- <b>respondents:</b> People who participate in a survey and respond to questions.
- <b>representative:</b> A sample is representative if it is similar to the population in ways that are important for the purposes of the study.
- <b>oversampled:</b> A group is oversampled if its members have a higher probability of being selected than members of other groups, usually to make sure that enough members are included to support valid conclusions.
- <b>variable:</b> In survey data, a variable is a collection of responses to questions or values computed from responses.
- <b>codebook:</b> A document that describes the variables in a dataset, and provides other information about the data.
- <b>recode:</b> A variable that is computed based on other variables in a dataset.
- <b>raw data:</b> Data that has not been processed after collection.
- <b>data cleaning:</b> A process for identifying and correcting errors in a dataset, dealing with missing values, and computing recodes.
- <b>statistic:</b> A value that describes or summarizes a property of a sample.
- <b>standard deviation:</b> A statistic that quantifies the spread of data around the mean.

## Chapter 2 Distributions

[2. Distributions](https://allendowney.github.io/ThinkStats/chap02.html)

Frequency tables contain variable values + the frequencies they appear with. This can represent the <b>distribution </b>of the variable. We can represent distributions empirically (using data) or using a mathematical model.

In this example, the motivating question is whether first babies tend to be earlier or later than other [babies.](http://babies.TO) To do this, we can start by comparing the distribution of pregnancy lengths for first babies vs others.

<figure><img src="/assets/img/notes/43d5543670d780c2ae04d1db38d3a7c2/b6c722ea36a9eca0.png" alt="" loading="lazy"></figure>

<p markdown="span">
Here, we've compared the distribution of firstborn and other babies. You can see that they look basically the same, although their counts aren't necessarily comparable. Comparing the means of the two groups shows that firstborns are born an average of 13 hours later than other babies, though this isn't statistically significant. However, there is a small difference in pregnancy length between these groups, which is sometimes referred to as an effect. 
</p>

There are various ways to quantify the magnitude of an effect, such as reporting it in relative or absolute terms. Another option is to report a standardised effect size, a statistic designed to quantify the effect in a way that's comparable across different quantities and groups.

<p markdown="span">
In this context, standardising means expressing the difference or effect as a multiple of the standard deviation. You can use the standard deviation of your entire sample, or you could use the standard deviation of different subgroups. For example, these could be firstborn and other-born babies. If different subgroups are substantially different, the standard deviation when putting them together is larger than that of an individual group, which can make the standardised effect size seem small. 
</p>

<p markdown="span">
The most common solution is to use the pooled standard deviation, which is the square root of the pooled variance, i.e. the weighted sum of the variances in the groups. In this context, weighted means sized according to the group size. So if one subgroup is larger than another, it gets more weight. A standardised effect size using a pooled standard deviation is called a Cohen's effect size. 
</p>

<p markdown="span">
Reporting results depends on who’s asking the question. As we’ll typically be using results scientifically, we may be interested in any real effects, no matter how small. It’s okay to be persuasive, and statistical reports and visualisations can tell a story. However, it’s important that they remain honest and acknowledge uncertainty and their limitations. 
</p>

#### Chapter 2 Glossary

<ul>
<li markdown="1">

- <b>Distribution</b>: The set of values and how frequently each value appears in a dataset.
</li>
<li markdown="1">
<b>Frequency table</b>: A mapping from values to frequencies.
</li>
<li markdown="1">
<b>Frequency</b>: The number of times a value appears in a sample.
</li>
<li markdown="1">
<b>Skewed:</b> A distribution is skewed if it is asymmetrical, with extreme quantities extending farther in one direction than the other.
</li>
<li markdown="1">
<b>Mode</b>: The most frequent quantity in a sample, or one of the most frequent quantities.
</li>
<li markdown="1">
<b>Uniform distribution</b>: A distribution in which all quantities have the same frequency.
</li>
<li markdown="1">
<b>Outlier</b>: An extreme quantity in a distribution.
</li>
<li markdown="1">
<b>Standardized:</b> A statistic is standardized if it is expressed in terms that are comparable across different datasets and domains.
</li>
<li markdown="1">
<b>Pooled standard deviation:</b> A statistic that combines data from two or more groups to compute a common standard deviation.
</li>
<li markdown="1">
<b>Cohen’s effect size:</b> A standardized statistic that quantifies the difference in the means of two groups.
</li>
<li markdown="1">
<b>Practically significant:</b> An effect is practically significant if it is big enough to matter in practice.
</li>
</ul>

## Chapter 3 Probability Mass Functions

[3. Probability Mass Functions](https://allendowney.github.io/ThinkStats/chap03.html)

<p markdown="span">
A probability mass function is a way of representing a distribution. In Chapter 2, we talked about frequency tables as a representation of the distribution of variables. Probability mass functions divide the frequency of a variable by the sum of the total number of variables to give the proportional probability of each variable within the distribution. A visualisation of this is shown below. 
</p>

<figure><img src="/assets/img/notes/43d5543670d780c2ae04d1db38d3a7c2/8e9d513db23ab299.png" alt="From Gemini" loading="lazy"><figcaption markdown="span">From Gemini</figcaption></figure>

<p markdown="span">
Because probability mass functions have been divided by their size, the sum of the probabilities within them is one, meaning the distribution is normalised. This makes PMFs useful instead of frequency tables because it allows us to compare multiple distributions without being misled by differences in sample sizes. 
</p>

<b>The Class Size Paradox</b>

The ratio of students : teachers in US colleges is 10:1, but many classes have much more than 10 students. How is that possible?

1. Students take 4-5 classes per semester while professors often teach 1 or 2
2. Small classes have small numbers of students, and large classes have many

<p markdown="span">
The basic idea here is about sampling bias: college students often overestimate the number of students in each class when asked to estimate the average class size. They give a higher average than the true average number of students per class. This is because larger classes have more people in them, so they're more likely to be observed. When you sample a group of students, there's a bias towards larger classes, meaning the actual average is often lower than the reported sample average. 
</p>

<figure><img src="/assets/img/notes/43d5543670d780c2ae04d1db38d3a7c2/a14fed0d2f1c79ed.png" alt="" loading="lazy"></figure>

<p markdown="span">
In In the observed distribution, there are fewer smaller classes and more large ones. The biased mean is 29.1, almost 25% higher than the real mean. It's possible to invert this operation. 
</p>

<p markdown="span">
Suppose you want to find the distribution of class sizes at a U.S. college, but you can't get reliable data. One option is to choose a random sample of students and ask how many students are in their class. This would give you the biased distribution, which you can then use to work backwards to estimate the real distribution. One way to do that would be to unbias a probability mass function by dividing the probabilities by their sizes. 
</p>

<b>Other visualisations</b>

<p markdown="span">
Frequency tables and probability mass functions are useful when exploring the data and trying to identify patterns and relationships. Once you've identified some patterns, it's a good idea to begin designing a visualisation that makes them as clear as possible. 
</p>

#### Chapter 3 Glossary

- <b>normalized:</b> A set of probabilities are normalized if they add up to 1.
- <b>probability mass function (PMF)</b>: A function that represents a distribution by mapping each quantity to its probability.

## Chapter 4 Cumulative Distribution Functions

[4. Cumulative Distribution Functions](https://allendowney.github.io/ThinkStats/chap04.html)

<p markdown="span">
Frequency tables and probability mass functions are the most familiar ways to represent distributions, but they also have their own limitations. One alternative is the cumulative distribution function, which is useful for computing percentiles and especially for comparing distributions. It can be used to compute percentile-based statistics to quantify the location, spread, and skewness of a distribution. 
</p>

<p markdown="span">
A percentile rank is the percentage of values in a distribution that are equal to or lower than a given value. For example, if a value is in the 90th percentile, it's higher than 90% of the distribution. 
</p>

<p markdown="span">
A cumulative distribution function (CFD) It's another way to describe the distribution of a set of values, along with a frequency table or a probability mass function. Given a specific value, the CDF computes the fraction of values less than or equal to that value. You can compute a CDF from a PMF. The way to do this is simply to cumulatively sum all the probabilities of lower values until you reach the highest value, where the cumulative probability should be one. You can see an illustration of this below from Gemini. 
</p>

<figure><img src="/assets/img/notes/43d5543670d780c2ae04d1db38d3a7c2/37035fbcf5f7ba43.png" alt="From Gemini" loading="lazy"><figcaption markdown="span">From Gemini</figcaption></figure>

<p markdown="span">
In this example, you can see that, in comparison with the probability mass function, where there was zero probability of picking the value four, the cumulative distribution function shows that the probability of getting four or less is the same as the probability of getting three or less. This is despite the fact that a value of four isn't present in our distribution at all. This reflects the <i>cumulative </i>probability distribution. 
</p>

<p markdown="span">
One way to think about a CDF is that, given a value, it computes something like a percentile rank, represented as a decimal between zero and one, rather than the probability of getting just that specific value. 
</p>

<figure><img src="/assets/img/notes/43d5543670d780c2ae04d1db38d3a7c2/11219061186a9939.png" alt="" loading="lazy"></figure>

For example, this CDF represents the average speeds of runners in a race. The orange line represents one given speed (&#126;8.7mph) which is the  &#126;94% percentile. This means around 94% of all speeds were ≤ 8.7mph

<b>Percentile based statistics</b>

<p markdown="span">
When working with frequency tables or probability mass functions, we can describe distributions using statistics like the mean and standard deviation. One drawback of statistics like these is that they’re very sensitive to outliers. A single extreme value can have a large effect on the mean, standard deviation and skewness of these distributions (see “Stats Ch4” notebook or ThinkStats for an illustrated example of this!). An alternative is to use percentile-based statistics, which tend to be more robust and less sensitive to outliers. This is one advantage of working with cumulative distribution functions compared with probability mass functions. 
</p>

Percentile-based statistics are more robust to outliers than mean-based measures because they rely on percentile rank rather than absolute values. Key measures include:

- Median: The 50th percentile, which identifies the central point of the distribution (similar to the mean)
- Interquartile Range (IQR): The difference between the 25th and 75th percentiles, which quantifies the spread of the distribution (similar to the standard deviation)
- Quartile Skewness: A measure of distribution asymmetry derived from the 25th, 50th, and 75th percentiles

(Reformatted this paragraph with AI)

#### Chapter 4 Glossary

- <b>percentile rank</b>: The percentage of values in a distribution that are less than or equal to a given quantity.
- <b>percentile</b>: The value in a distribution associated with a given percentile rank.
- <b>cumulative distribution function (CDF)</b>: A function that maps a value to the proportion of the distribution less than or equal to that value.
- <b>quantile</b>: The value in a distribution that is greater than or equal to a given proportion of values.
- <b>robust</b>: A statistic is robust if it is less affected by extreme values or outliers.
- <b>interquartile range (IQR)</b>: The difference between the 75th and 25th percentiles, used to measure the spread of a distribution.
{% endraw %}
